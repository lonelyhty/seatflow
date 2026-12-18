import io
import tkinter as tk
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

import seat_reserver_app
from seat_reserver.gui import SeatApp
from seat_reserver._fixtures import fixture_settings
from seat_reserver.schools import location_key


class EntryPointTests(unittest.TestCase):
    def test_offline_preview_excludes_live_seat_test(self):
        with patch.object(seat_reserver_app, "run_gui") as gui, redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as exit_code:
                seat_reserver_app.main(["--preview", "--test-seats"])
            self.assertEqual(exit_code.exception.code, 2)
            gui.assert_not_called()
            seat_reserver_app.main(["--preview"])
            gui.assert_called_once_with(preview=True, no_autostart=False, test_seats=False)


class GuiTests(unittest.TestCase):
    def test_offline_preview_never_loads_saves_or_starts(self):
        root = tk.Tk()
        with (patch("seat_reserver.gui.load_settings") as read, patch("seat_reserver.gui.save_settings") as save,
              patch("seat_reserver.gui.ReservationRunner") as browser, patch("seat_reserver.gui.messagebox.showerror")):
            app = SeatApp(root, preview=True, test_seats=True)
            self.addCleanup(app.close)
            self.assertIsNone(app.pending_autostart)
            for button in (app.save_button, app.test_button, app.start_button, app.logs_button):
                self.assertTrue(button.instate(["disabled"]))
            app.save()
            app.start()
            app.start(test_mode=True)
            self.assertIsNone(app.worker)
            read.assert_not_called()
            save.assert_not_called()
            browser.assert_not_called()

    def test_test_and_reservation_dispatch_only_to_a_single_browser(self):
        root = tk.Tk()
        settings = fixture_settings(account="fixture-user", password="fixture-password", seats="061")
        with patch("seat_reserver.gui.load_settings", return_value=settings):
            app = SeatApp(root, no_autostart=True)
        self.addCleanup(app.close)
        plan = app.collect().plan()
        for preview in (True, False):
            with self.subTest(preview=preview), patch("seat_reserver.gui.ReservationRunner") as browser:
                app.work(settings, plan, preview)
                browser.assert_called_once()
                browser.return_value.run.assert_called_once_with(settings, plan, preview=preview)

    def test_explicit_test_start_never_schedules_a_reservation(self):
        root = tk.Tk()
        settings = fixture_settings(account="fixture-user", password="fixture-password", seats="061", autostart=True)
        try:
            with patch("seat_reserver.gui.load_settings", return_value=settings), patch.object(SeatApp, "start") as start:
                app = SeatApp(root, test_seats=True)
                root.after(700, root.quit)
                root.mainloop()
                start.assert_called_once_with(test_mode=True, save=False)
        finally:
            app.close()

    def test_form_is_visible_and_password_is_masked(self):
        root = tk.Tk()
        try:
            app = SeatApp(root, preview=True)
            app.remember_catalog({"kind": "catalog", "campus": app.vars["campus"].get(), "floor": "3F", "day": "2030-04-10", "interval": "20:00-21:30", "labels": ["001", "061"]})
            root.update()
            for widget, _ in app.form_widgets:
                parent = widget.master
                self.assertLessEqual(widget.winfo_y() + widget.winfo_height(), parent.winfo_height(), str(widget))
                self.assertLessEqual(widget.winfo_x() + widget.winfo_width(), parent.winfo_width(), str(widget))
            password = next(w for w, _ in app.form_widgets if str(w.cget("textvariable")) == str(app.vars["password"]))
            self.assertTrue(password.cget("show"))
            self.assertEqual(str(app.date_entry.cget("state")), "disabled")
            self.assertFalse(app.worker)
        finally:
            app.close()

    def test_floor_change_clears_and_restores_only_its_own_candidates(self):
        root = tk.Tk()
        try:
            app = SeatApp(root, preview=True)
            app.vars["floor"].set("3F")
            app.vars["seats"].set("584,487")
            app.vars["floor"].set("2F")
            self.assertEqual(app.vars["seats"].get(), "")
            app.vars["seats"].set("110,120")
            app.vars["floor"].set("3F")
            self.assertEqual(app.vars["seats"].get(), "584,487")
            saved = app.collect()
            self.assertEqual(saved.floor_seats[location_key(saved.entry_url, saved.campus, "2F")], "110,120")
            app.remember_catalog({"kind": "catalog", "campus": saved.campus, "floor": "2F", "day": "2030-04-10", "labels": ["110", "120"]})
            self.assertEqual(str(app.pick_button.cget("state")), "disabled")
            app.vars["floor"].set("2F")
            self.assertEqual(str(app.pick_button.cget("state")), "normal")
            app.vars["seats"].set("584")
            with self.assertRaises(ValueError):
                app.validate_catalog(app.collect())
        finally:
            app.close()

    def test_picker_uses_this_floor_catalog_and_preserves_priority(self):
        root = tk.Tk()
        try:
            app = SeatApp(root, preview=True)
            app.vars["floor"].set("2F")
            app.vars["seats"].set("120,110")
            app.remember_catalog({"kind": "catalog", "campus": app.vars["campus"].get(), "floor": "2F", "day": "2030-04-10", "labels": ["0007", "110", "120"]})
            app.choose_seats()
            root.update()
            def descendants(widget):
                result = list(widget.winfo_children())
                for child in widget.winfo_children():
                    result.extend(descendants(child))
                return result
            lists = [w for w in descendants(app.picker_window) if isinstance(w, tk.Listbox)]
            self.assertEqual(lists[0].get(0, "end"), ("0007", "110", "120"))
            self.assertEqual(lists[1].get(0, "end"), ("120", "110"))
            button = next(w for w in descendants(app.picker_window) if w.winfo_class() == "TButton" and w.cget("text") == "使用这些候选座位")
            button.invoke()
            self.assertEqual(app.vars["seats"].get(), "120,110")
        finally:
            app.close()


if __name__ == "__main__":
    unittest.main()
