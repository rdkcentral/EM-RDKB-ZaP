# If not stated otherwise in this file or this component LICENSE file the
# following copyright and licenses apply:
#
# Copyright 2026 RDK Management
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import time
from rdkbmeshzap.common_utils import client_utils, device_utils, report_logger

def test_em_fronthaul_ssid_propagation(initialize):
    """Change the Controller fronthaul SSID and verify propagation and client association."""
    report_logger.print_test("Entering test_em_fronthaul_ssid_propagation")
    extenders = []
    devices = []
    clients = []
    original_ssid = None
    original_password = None
    update_attempted = False
    try:
        report_logger.print_step("STEP 1: Identify enabled Extenders")
        extenders = device_utils.get_enabled_extenders(initialize)
        report_logger.print_info(f"INFO: Enabled Extenders: {extenders}")
        if not extenders:
            report_logger.print_error("FAIL: No enabled Extenders are configured for SSID propagation validation")
            return
        devices = ["controller", *extenders]
        report_logger.print_step("STEP 2: Get the original fronthaul SSID and passphrase")
        try:
            original_ssid, original_password = initialize.get_fronthaul_credentials("controller", "cli")
            original_password = str(original_password).strip()
        except Exception as error:
            report_logger.print_error(f"FAIL: Could not read the original fronthaul credentials: {error}")
            return
        if not original_ssid or not original_password:
            report_logger.print_error("FAIL: Unable to fetch fronthaul credentials.")
            return
        target_ssid = str(initialize.get_random_ssid()).strip()
        if not target_ssid or target_ssid == original_ssid:
            report_logger.print_error("FAIL: Could not generate a new fronthaul SSID")
            return
        report_logger.print_step("STEP 3: Set the new Controller fronthaul SSID")
        update_attempted = True
        try:
            initialize.set_ssid("controller", "mld_iface_index", target_ssid, "gui")
        except Exception as error:
            report_logger.print_error(f"FAIL: Could not set the Controller fronthaul SSID: {error}")
            return
        report_logger.print_step("STEP 4: Validate SSID in the Controller OneWifiMesh database")
        time.sleep(10)
        try:
            controller_ssid, _ = initialize.get_fronthaul_credentials("controller", "cli")
        except Exception as error:
            report_logger.print_error(
                f"FAIL: Could not read the Controller OneWifiMesh SSID: {error}")
            return
        if str(controller_ssid).strip() != target_ssid:
            report_logger.print_error("FAIL: New SSID was not found in the Controller OneWifiMesh database")
            return
        report_logger.print_success("PASS: New SSID is present in the Controller OneWifiMesh database")

        report_logger.print_step("STEP 5: Verify Controller SSID update and propagation to enabled Extenders")
        for device in devices:
            try:
                initialize.check_ssid(device, "mld_iface_index", target_ssid, "cli")
            except Exception as error:
                report_logger.print_error(f"FAIL: SSID update or propagation validation failed on {device}: {error}")
                return
        report_logger.print_success(f"PASS: New SSID is active on the Controller and propagated to enabled Extenders: {', '.join(extenders)}")
        report_logger.print_step("STEP 6: Connect present WLAN clients using the new SSID")
        clients = [
            client
            for client in device_utils.get_enabled_clients(initialize)
            if initialize.read_from_database(client, "device_present")
        ]
        if not clients:
            report_logger.print_error("FAIL: No present WLAN clients are available for association validation")
            return
        for client in clients:
            if not client_utils.remove_and_connect_client(initialize, client, target_ssid, original_password):
                report_logger.print_error(f"FAIL: {client} failed to connect to the new SSID")
                continue
            if not client_utils.verify_client_association(initialize, client):
                report_logger.print_error(f"FAIL: {client} association could not be verified")
            else:
                report_logger.print_success(f"PASS: {client} connected and associated using the new SSID")
    except Exception as error:
        report_logger.print_error(f"FAIL: Fronthaul SSID propagation test failed: {error}")
    finally:
        if update_attempted and original_ssid is not None and original_password is not None:
            try:
                report_logger.print_step("STEP 7: Restore the original SSID and verify propagation")
                initialize.set_ssid("controller", "mld_iface_index", original_ssid, "gui")
                time.sleep(10)
                restoration_valid = True
                try:
                    restored_controller_ssid, _ = initialize.get_fronthaul_credentials("controller", "cli")
                    if str(restored_controller_ssid).strip() != original_ssid:
                        report_logger.print_error("FAIL: Original SSID was not restored in the Controller OneWifiMesh database")
                        restoration_valid = False
                except Exception as error:
                    report_logger.print_error(f"FAIL: Could not read the restored Controller OneWifiMesh SSID: {error}")
                    restoration_valid = False
                for device in devices:
                    try:
                        initialize.check_ssid(device, "mld_iface_index", original_ssid, "cli")
                    except Exception as error:
                        report_logger.print_error(f"FAIL: Original SSID did not restore or propagate to {device}: {error}")
                        restoration_valid = False
                if restoration_valid:
                    report_logger.print_success(f"PASS: Original SSID restored in the Controller database and propagated to enabled Extenders")
                    clients = [
                        client
                        for client in device_utils.get_enabled_clients(initialize)
                        if initialize.read_from_database(client, "device_present")
                    ]
                    if not clients:
                        report_logger.print_error("FAIL: No present WLAN clients were available to reconnect to the restored SSID")
                    for client in clients:
                        if not client_utils.remove_and_connect_client(initialize, client, original_ssid, original_password):
                            report_logger.print_error(f"FAIL: {client} could not reconnect to the restored SSID")
                        elif not client_utils.verify_client_association(initialize, client):
                            report_logger.print_error(f"FAIL: {client} association could not be verified after restoring the SSID")
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not restore the original SSID: {error}")
        report_logger.print_test("Exiting test_em_fronthaul_ssid_propagation")
