import functools
import pathlib
import sys

import vasyan_core as core

SYSTEMD_SERVICE_NAME = 'vasyan-crawler.service'
SYSTEMD_SERVICE_TEMPLATE = '''
[Unit]
Description=Vasyan crawler service
After={timer_name}

[Service]
Type=oneshot
ExecStart={path_app} run -c {path_config}

[Install]
WantedBy=xdg-desktop-autostart.target
'''

SYSTEMD_TIMER_NAME = 'vasyan-crawler.timer'
SYSTEMD_TIMER_TEMPLATE = '''
[Unit]
Description=Vasyan crawler service timer
Requires={service_name}

[Timer]
Unit={service_name}
OnCalendar={calendar}

[Install]
WantedBy=timers.target
'''


class Cli(core.Cli):
    @functools.cached_property
    def _systemd(self) -> core.SystemdWrapper:
        return core.SystemdWrapper()

    def _get_systemd_service_unit_data(self, timer_name: str, config: str) -> str:
        path_config = pathlib.Path(config)
        if not path_config.is_file():
            core.utils.terminate(f'Config file is not found: {config}')

        unit_data = SYSTEMD_SERVICE_TEMPLATE.format(
            path_app=sys.argv[0],
            path_config=path_config.absolute(),
            timer_name=timer_name,
        )
        return unit_data.strip()

    def _get_systemd_timer_unit_data(self, service_name: str, calendar: str) -> str:
        check_result = core.utils.run_command(f'systemd-analyze calendar "{calendar}" > /dev/null 2>&1')
        if not check_result:
            core.utils.terminate(f'Calendar string has wrong format: "{calendar}"')

        unit_data = SYSTEMD_TIMER_TEMPLATE.format(
            service_name=service_name,
            calendar=calendar
        )
        return unit_data.strip()

    def install(self, *, config: str, calendar: str) -> None:
        core.configure_logger()
        systemd_timer_unit_data = self._get_systemd_timer_unit_data(
            service_name=SYSTEMD_SERVICE_NAME,
            calendar=calendar
        )
        systemd_service_unit_data = self._get_systemd_service_unit_data(
            timer_name=SYSTEMD_TIMER_NAME,
            config=config
        )

        self._systemd.stop(SYSTEMD_TIMER_NAME, missing_ok=True)
        self._systemd.stop(SYSTEMD_SERVICE_NAME, missing_ok=True)

        self._systemd.create(SYSTEMD_TIMER_NAME, systemd_timer_unit_data)
        self._systemd.create(SYSTEMD_SERVICE_NAME, systemd_service_unit_data)

        self._systemd.enable(SYSTEMD_TIMER_NAME)
        self._systemd.start(SYSTEMD_TIMER_NAME)

        core.logger.success('Vasyan crawler has been installed...')
