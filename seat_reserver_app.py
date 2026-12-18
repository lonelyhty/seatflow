from __future__ import annotations

import argparse

from seat_reserver.gui import main as run_gui


def main(argv=None):
    parser = argparse.ArgumentParser(description="SeatFlow · 单账号网页预约。仅限本人在学校与平台允许时使用。")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preview", action="store_true", help="离线预览，不读取或保存配置，不登录或提交预约")
    parser.add_argument("--no-autostart", action="store_true", help="读取已有配置但等待手动启动")
    mode.add_argument("--test-seats", action="store_true", help="读取已有配置并启动选座测试，不启动正式预约")
    arguments = parser.parse_args(argv)
    run_gui(preview=arguments.preview, no_autostart=arguments.no_autostart, test_seats=arguments.test_seats)


if __name__ == "__main__":
    main()
