"""
IIS Application Pool Monitor
Parses applicationHost.config for App Pool configuration and ships
structured log events via local OneAgent log ingest endpoint.
"""

import json
import logging
import os
import socket
import datetime
import urllib.request
import xml.etree.ElementTree as ET

from dynatrace_extension import Extension

logger = logging.getLogger(__name__)

LOG_INGEST_URL = "http://127.0.0.1:14499/v2/logs/ingest"
APP_HOST_CONFIG = os.path.join(
    os.environ.get("SystemRoot", r"C:\Windows"),
    "System32", "inetsrv", "config", "applicationHost.config"
)


class IISAppPoolExtension(Extension):

    def initialize(self):
        logger.info("IIS AppPool Monitor initialized")
        logger.info(f"Config path: {APP_HOST_CONFIG}")

    def query(self):
        """Called on each polling interval by the SDK."""
        try:
            pools = self._parse_config()
            if not pools:
                logger.warning("No App Pools found in applicationHost.config")
                return

            events = self._build_log_events(pools)
            self._ingest_logs(events)

            logger.info(f"Processed {len(pools)} App Pools")

        except Exception as e:
            logger.error(f"Error collecting App Pool data: {e}")

    def _parse_config(self):
        """Parse applicationHost.config and extract App Pool details."""
        pools = []
        try:
            tree = ET.parse(APP_HOST_CONFIG)
            root = tree.getroot()

            # App Pools live under system.applicationHost/applicationPools
            app_pools = root.find(
                ".//system.applicationHost/applicationPools"
            )
            if app_pools is None:
                logger.warning("No applicationPools section found in config")
                return pools

            for pool in app_pools.findall("add"):
                pool_data = {
                    "name": pool.get("name", "Unknown"),
                    "mgd_version": pool.get("managedRuntimeVersion", ""),
                    "mgd_mode": pool.get("managedPipelineMode", "Integrated"),
                    "auto_start": pool.get("autoStart", "true"),
                    "start_mode": pool.get("startMode", "OnDemand"),
                }

                # Extract process model identity if present
                process_model = pool.find("processModel")
                if process_model is not None:
                    pool_data["identity_type"] = process_model.get("identityType", "ApplicationPoolIdentity")
                    pool_data["user_name"] = process_model.get("userName", "")
                else:
                    pool_data["identity_type"] = "ApplicationPoolIdentity"
                    pool_data["user_name"] = ""

                pools.append(pool_data)

            logger.info(f"Parsed {len(pools)} App Pools from config")

        except FileNotFoundError:
            logger.error(f"Config file not found: {APP_HOST_CONFIG}")
        except ET.ParseError as e:
            logger.error(f"Failed to parse XML: {e}")
        except Exception as e:
            logger.error(f"Error reading config: {e}")

        return pools

    def _build_log_events(self, pools):
        """Build structured log events from parsed App Pool data."""
        events = []
        hostname = socket.gethostname()
        timestamp = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"

        for pool in pools:
            event = {
                "timestamp": timestamp,
                "severity": "info",
                "content": f"IIS AppPool: {pool['name']} (Mode:{pool['mgd_mode']}, Runtime:{pool['mgd_version']}, AutoStart:{pool['auto_start']})",
                "log.source": "iis.apppool.monitor",
                "host.name": hostname,
                "apppool.name": pool["name"],
                "apppool.mgd_version": pool["mgd_version"],
                "apppool.mgd_mode": pool["mgd_mode"],
                "apppool.auto_start": pool["auto_start"],
                "apppool.start_mode": pool["start_mode"],
                "apppool.identity_type": pool["identity_type"],
                "apppool.user_name": pool["user_name"],
            }
            events.append(event)

        return events

    def _ingest_logs(self, events):
        """POST structured log events to local OneAgent ingest endpoint."""
        try:
            payload = json.dumps(events).encode("utf-8")
            req = urllib.request.Request(
                LOG_INGEST_URL,
                data=payload,
                headers={"Content-Type": "application/json; charset=utf-8"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10) as response:
                logger.info(f"Log ingest response: {response.status} — sent {len(events)} events")
        except Exception as e:
            logger.error(f"Failed to ingest logs: {e}")


def main():
    IISAppPoolExtension().run()


if __name__ == "__main__":
    main()
