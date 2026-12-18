"""School configuration and isolated browser checks using synthetic data."""
from __future__ import annotations

import json
import tempfile
import threading
import tkinter as tk
import unittest
from dataclasses import replace
from datetime import datetime, time
from pathlib import Path
from unittest.mock import patch

from ._fixtures import ENTRY_URL
from .credentials import load_settings, save_settings
from .gui import SeatApp
from .model import CHINA_TZ, Settings, parse_record
from .runner import ReservationRunner
from .schools import SchoolEntry, binding_prompt


def school_settings(index=1):
    return Settings(account=f'dummy-school-user-{index}', password='dummy-only-password',
                    school_name=f'模拟学校{index}',
                    entry_url=f'https://office.chaoxing.com/front/third/apps/seat/index?fidEnc=dummy{index}&mappId={index}',
                    campus='东馆', floor='阅览区', third_level='自习室A', seats='3',
                    days_ahead=7, release_days_before=2, release_time='07:30', start_time='06:00',
                    end_time='07:00', time_unit=15, autostart=False)


class SchoolConfigTests(unittest.TestCase):
    def test_new_account_requires_entry_before_any_network_or_browser(self):
        with tempfile.TemporaryDirectory() as folder:
            settings = load_settings(Path(folder) / 'not-yet-saved.json')
        self.assertEqual((settings.school_name, settings.entry_url, settings.campus, settings.floor), ('', '', '', ''))
        self.assertFalse(settings.autostart)
        settings.account, settings.password = 'dummy-new', 'dummy-password'
        with patch('seat_reserver.runner.sync_playwright') as browser:
            with self.assertRaisesRegex(ValueError, '尚未设置学校预约入口'):
                ReservationRunner(lambda _: None, threading.Event()).run(settings, None, login_only=True)
            browser.assert_not_called()

    def test_school_label_alone_never_selects_an_entry(self):
        settings = Settings(account='dummy', password='dummy', school_name='示例学校')
        self.assertEqual((settings.entry_url, settings.campus, settings.floor), ('', '', ''))
        with self.assertRaisesRegex(ValueError, '尚未设置学校预约入口'):
            settings.validate_account()
        self.assertFalse(settings.autostart)

    def test_legacy_saved_account_without_entry_requires_configuration(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            save_settings(school_settings(), path)
            payload = json.loads(path.read_text(encoding='utf-8'))
            payload['settings'].pop('school_name')
            payload['settings'].pop('entry_url')
            path.write_text(json.dumps(payload), encoding='utf-8')
            restored = load_settings(path)
            with self.assertRaisesRegex(ValueError, '尚未设置学校预约入口'):
                restored.validate_account()
        self.assertEqual(restored.entry_url, '')
        self.assertEqual(restored.school_name, '')

    def test_school_page_match_rejects_other_application_and_duplicate_identifiers(self):
        entry = SchoolEntry.parse(school_settings().entry_url)
        self.assertTrue(entry.matches_page(entry.url))
        self.assertTrue(entry.matches_page(entry.url.replace('/index?', '/list?').split('&mappId')[0]))
        for value in (ENTRY_URL, entry.url + '&fidEnc=dummy1', entry.url + '#fragment',
                      entry.url.replace('mappId=1', 'mappId=99')):
            with self.subTest(value=value):
                self.assertFalse(entry.matches_page(value))

    def test_binding_messages_distinguish_required_and_completed_identity(self):
        for text in ('请先绑定学号/工号', '需要认证单位身份', '学号未绑定', '绑定您的工号'):
            self.assertTrue(binding_prompt(text), text)
        for text in ('无需绑定学号', '不用认证单位身份', '已绑定工号', '学号：123456', '已认证单位身份'):
            self.assertFalse(binding_prompt(text), text)

    def test_saved_room_number_needs_manual_review_before_any_autostart(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            settings = replace(school_settings(), autostart=True)
            save_settings(settings, path)
            payload = json.loads(path.read_text(encoding='utf-8'))
            payload['settings']['room_id'] = 12
            path.write_text(json.dumps(payload), encoding='utf-8')
            restored = load_settings(path)
            self.assertFalse(restored.autostart)
            self.assertEqual((restored.campus, restored.floor, restored.third_level, restored.seats), ('', '', '', ''))
            self.assertFalse(any(restored.floor_seats.values()))
            with self.assertRaises(ValueError):
                restored.plan()
            self.assertNotIn('room_id', restored.public_dict())

    def test_saved_browser_settings_preserve_the_original_school_and_seats(self):
        settings = school_settings()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            save_settings(settings, path)
            payload = json.loads(path.read_text(encoding='utf-8'))
            payload['settings']['room_id'] = 0
            path.write_text(json.dumps(payload), encoding='utf-8')
            self.assertEqual(load_settings(path), settings)

    def test_entry_normalization_preserves_school_and_application(self):
        source = 'https://office.chaoxing.com/front/third/apps/seat/list?deptIdEnc=dummy& mappId=7'.replace('& ', '&')
        entry = SchoolEntry.parse(source)
        self.assertEqual((entry.department, entry.app_id), ('dummy', '7'))
        self.assertEqual(entry.url, 'https://office.chaoxing.com/front/third/apps/seat/index?fidEnc=dummy&mappId=7')

    def test_foreign_hosts_wrong_paths_and_ambiguous_identifiers_are_rejected(self):
        for value in ('http://office.chaoxing.com/front/third/apps/seat/index?fidEnc=x&mappId=1',
                      ENTRY_URL.replace('office.chaoxing.com', 'office.chaoxing.com.example.org'),
                      ENTRY_URL.replace('office.chaoxing.com', 'user@office.chaoxing.com'),
                      ENTRY_URL.replace('office.chaoxing.com', 'office.chaoxing.com:444'),
                      ENTRY_URL.replace('/index', '/cancel'), ENTRY_URL + '&fidEnc=other',
                      ENTRY_URL + '&deptIdEnc=other', ENTRY_URL.split('&mappId')[0], ENTRY_URL + '#secret'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                SchoolEntry.parse(value)

    def test_other_school_hours_days_and_non_numeric_floor_are_configurable(self):
        settings = school_settings()
        now = datetime(2030, 4, 27, 12, tzinfo=CHINA_TZ)
        settings.date_mode = 'specific'
        settings.booking_date = '2030-04-30'
        target = settings.plan(now)
        self.assertEqual(target.trigger, datetime(2030, 4, 28, 7, 30, tzinfo=CHINA_TZ))
        self.assertEqual(target.start, time(6))
        self.assertEqual(target.time_unit, 15)
        self.assertIn('自习室A', target.summary())
        self.assertEqual(target.time_cells, ('06:00-06:15', '06:45-07:00'))

    def test_generic_browser_record_keeps_third_level(self):
        record = parse_record('06:00-07:00 待履约', '东馆 - 阅览区 - 自习室A 座位 003', '2030.04.28', '待履约')
        self.assertIsNotNone(record)
        self.assertEqual((record.campus, record.floor, record.third_level), ('东馆', '阅览区', '自习室A'))
        target = school_settings().plan(datetime(2030, 4, 27, 12, tzinfo=CHINA_TZ))
        self.assertTrue(record.matches(target, '3'))
        self.assertFalse(record.matches(replace(target, third_level='自习室B'), '3'))


class SchoolGuiTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.app = SeatApp(self.root, preview=True)
        self.addCleanup(self.app.close)

    def test_school_dialog_applies_manual_fields_without_login_or_lookup(self):
        app = self.app
        with patch('seat_reserver.runner.sync_playwright') as browser:
            app.edit_school()
            dialog = app.school_dialog
            self.assertNotIn('room_id', dialog.vars)
            self.assertFalse(hasattr(dialog, 'query_button'))
            expected = school_settings()
            for key in ('school_name', 'entry_url', 'campus', 'floor', 'third_level',
                        'release_time', 'release_days_before', 'days_ahead', 'time_unit'):
                dialog.vars[key].set(str(getattr(expected, key)))
            self.root.update()
            self.assertLessEqual(dialog.apply_button.winfo_rooty() + dialog.apply_button.winfo_height(),
                                 dialog.window.winfo_rooty() + dialog.window.winfo_height())
            dialog.apply()
            self.assertFalse(dialog.window.winfo_exists())
            actual = app.collect()
            for key in dialog.vars:
                self.assertEqual(getattr(actual, key), getattr(expected, key), key)
            self.assertIsNone(app.worker)
            browser.assert_not_called()

    def test_change_of_entry_requires_new_location_and_time_rules(self):
        self.app.apply_school(school_settings())
        self.app.edit_school()
        dialog = self.app.school_dialog
        dialog.vars['entry_url'].set(ENTRY_URL)
        for name in ('campus', 'floor', 'third_level', 'release_time', 'release_days_before', 'days_ahead', 'time_unit'):
            self.assertEqual(dialog.vars[name].get(), '', name)
        dialog.apply()
        self.assertTrue(dialog.window.winfo_exists())
        self.assertEqual(self.app.collect().entry_url, school_settings().entry_url)

    def test_switching_school_clears_seats_then_restores_only_own_choices(self):
        app = self.app
        app.vars['seats'].set('061')
        app.apply_school(school_settings())
        self.assertEqual(app.vars['seats'].get(), '')
        app.vars['seats'].set('3')
        app.apply_school(school_settings(2))
        self.assertEqual(app.vars['seats'].get(), '')
        app.apply_school(school_settings())
        self.assertEqual(app.vars['seats'].get(), '3')

    def test_editing_floor_clears_previous_subregion(self):
        self.app.apply_school(school_settings())
        self.app.vars['floor'].set('新区域')
        self.assertEqual(self.app.collect().third_level, '')


class SchoolBrowserLoginTests(unittest.TestCase):
    """Intercept every browser request; no school site or real credentials are used."""
    def run_login(self, *, binding=False, wrong_redirect=False, hidden_binding=False):
        settings = school_settings()
        requests, events = [], []
        authenticated = False
        selected = settings.entry_url

        def handle(route):
            nonlocal authenticated
            request = route.request
            requests.append(request)
            if request.url == selected and (not authenticated or wrong_redirect):
                target = ENTRY_URL if wrong_redirect else 'https://passport2.chaoxing.com/login'
                route.fulfill(content_type='text/html', body=f'<script>location.replace({json.dumps(target)});</script>')
            elif request.url == selected:
                body = '<p>请绑定您的学号/工号</p>' if binding else '<button>预约选座</button>'
                if hidden_binding:
                    body += '<div style="display:none">请绑定学号</div><script>const prompt="请绑定工号";</script>'
                route.fulfill(content_type='text/html; charset=utf-8', body=body)
            elif request.url == 'https://passport2.chaoxing.com/login':
                route.fulfill(content_type='text/html; charset=utf-8', body=f'''<input id="phone" name="account">
                    <input id="pwd" name="password" type="password">
                    <button id="loginBtn" onclick='fetch("/fixture-login", {{method: "POST"}}).then(() => {{location.href={json.dumps(ENTRY_URL)};}})'>登录</button>''')
            elif request.url == 'https://passport2.chaoxing.com/fixture-login':
                self.assertEqual(request.method, 'POST')
                authenticated = True
                route.fulfill(content_type='application/json', body='{"status":true}')
            elif request.url == ENTRY_URL:
                # A stale callback can land on another school's binding prompt.
                body = '<p>请先绑定工号</p>' if wrong_redirect else '<button>预约选座</button>'
                route.fulfill(content_type='text/html; charset=utf-8', body=body)
            else:
                route.fulfill(status=404, body='Unknown fixture URL')

        class RoutedRunner(ReservationRunner):
            def login(self, page):
                self.context.route('**/*', handle)
                self.context.set_offline(True)
                return super().login(page)

        runner = RoutedRunner(events.append, threading.Event(), headless=True, keep_open=False,
                              service_workers='block')
        code = runner.run(settings, None, login_only=True)
        return code, requests, events

    def test_browser_stale_callback_returns_to_selected_school_and_ignores_hidden_template(self):
        code, requests, events = self.run_login(hidden_binding=True)
        self.assertEqual(code, 'LOGIN_READY', events)
        self.assertEqual(requests[-1].url, school_settings().entry_url)
        self.assertEqual(sum(r.method == 'POST' for r in requests), 1)

    def test_browser_selected_school_binding_stops_after_one_login_without_submission(self):
        code, requests, events = self.run_login(binding=True)
        self.assertEqual(code, 'MANUAL_REQUIRED', events)
        self.assertEqual(sum(r.method == 'POST' for r in requests), 1)
        self.assertTrue(any('核对当前预约入口' in e['text'] for e in events))
        self.assertFalse(any('/data/apps/seat/' in r.url for r in requests))

    def test_browser_wrong_school_entry_does_not_report_login_success(self):
        code, requests, events = self.run_login(wrong_redirect=True)
        self.assertEqual(code, 'ERROR', events)
        self.assertTrue(any('学校入口不一致' in e['text'] for e in events))
        self.assertFalse(any(r.method == 'POST' for r in requests))


if __name__ == '__main__':
    unittest.main()
