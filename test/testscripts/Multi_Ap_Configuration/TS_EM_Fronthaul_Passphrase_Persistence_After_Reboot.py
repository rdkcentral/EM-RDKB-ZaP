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
from rdkbmeshzap.common_utils import client_utils, device_utils, recovery_utils, report_logger
from rdkbmeshzap.common_utils.multi_ap_configuration_utils import get_random_password

def test_em_fronthaul_passphrase_persistence_after_reboot(initialize):
    """
    Verify that a changed Controller fronthaul passphrase persists after reboot.
    """
    report_logger.print_test("Entering test_em_fronthaul_passphrase_persistence_after_reboot")
    clients = []
    original_ssid = None
    original_password = None
    update_attempted = False
    try:
        report_logger.print_step("STEP 1: Get the original fronthaul SSID and passphrase")
        try:
            original_ssid, original_password = initialize.get_fronthaul_credentials("controller", "cli")
            original_ssid = str(original_ssid).strip()
            original_password = str(original_password).strip()
        except Exception as error:
            report_logger.print_error(f"FAIL: Could not read the original fronthaul credentials: {error}")
            return
        if not original_ssid or not original_password:
            report_logger.print_error("FAIL: Unable to fetch fronthaul credentials.")
            return

        target_password = get_random_password()
        while target_password == original_password:
            target_password = get_random_password()
        report_logger.print_step("STEP 2: Set the new Controller fronthaul passphrase")
        update_attempted = True
        try:
            initialize.set_fronthaul_password("controller", target_password, "gui")
        except Exception as error:
            report_logger.print_error(f"FAIL: Could not set the Controller fronthaul passphrase: {error}")
            return

        report_logger.print_step("STEP 3: Validate the new passphrase in the Controller OneWifiMesh database")
        time.sleep(10)
        try:
            controller_ssid, controller_password = initialize.get_fronthaul_credentials("controller", "cli")
        except Exception as error:
            report_logger.print_error(f"FAIL: Could not read the Controller OneWifiMesh credentials: {error}")
            return
        if ( str(controller_ssid).strip() != original_ssid or str(controller_password).strip() != target_password ):
            report_logger.print_error("FAIL: New passphrase was not found with the original SSID in the Controller OneWifiMesh database")
            return
        report_logger.print_success("PASS: New passphrase is present in the Controller OneWifiMesh database")

        report_logger.print_step("STEP 4: Reboot the Controller and wait for recovery")
        reboot_started_at = time.monotonic()
        try:
            initialize.reboot_device("controller", method="cli")
        except Exception as error:
            report_logger.print_error(f"FAIL: Controller reboot command failed: {error}")
            return
        time.sleep(30)
        recovery_results = {}
        recovery_utils.recover_device( initialize, "controller", reboot_started_at, recovery_results, recovery_type="controller", )
        recovery_time = recovery_results.get("controller")
        if not isinstance(recovery_time, (int, float)) or isinstance(recovery_time, bool):
            report_logger.print_error(f"FAIL: Controller recovery failed: {recovery_time}")
            return
        try:
            if not initialize.is_device_alive("controller"):
                report_logger.print_error("FAIL: Controller is not reachable after recovery")
                return
        except Exception as error:
            report_logger.print_error(f"FAIL: Controller reachability check failed: {error}")
            return
        report_logger.print_success(f"PASS: Controller recovered in {recovery_time:.1f}s")
        report_logger.print_step("STEP 4.1: Verify enabled Extenders recovered after Controller reboot")
        extenders = device_utils.get_enabled_extenders(initialize)
        for extender in extenders:
            extender_started_at = time.monotonic()
            recovery_utils.recover_device(initialize, extender, extender_started_at, recovery_results, recovery_type="agent")
            extender_recovery_time = recovery_results.get(extender)
            if not isinstance(extender_recovery_time, (int, float)) or isinstance(extender_recovery_time, bool):
                report_logger.print_error(f"FAIL: {extender} did not recover after Controller reboot: {extender_recovery_time}")
                continue
            report_logger.print_success(f"PASS: {extender} recovered after Controller reboot in {extender_recovery_time:.1f}s")
        report_logger.print_step("STEP 5: Verify passphrase persistence in the Controller database")
        time.sleep(10)
        try:
            controller_ssid, controller_password = initialize.get_fronthaul_credentials("controller", "cli")
        except Exception as error:
            report_logger.print_error(f"FAIL: Could not read post-reboot Controller credentials: {error}")
            return
        if ( str(controller_ssid).strip() != original_ssid or str(controller_password).strip() != target_password ):
            report_logger.print_error("FAIL: New passphrase did not persist in the Controller database after reboot")
            return
        report_logger.print_success("PASS: New passphrase persisted in the Controller OneWifiMesh database")

        report_logger.print_step("STEP 6: Connect present WLAN clients using the persisted passphrase")
        clients = [ client for client in device_utils.get_enabled_clients(initialize) if initialize.read_from_database(client, "device_present") ]
        if not clients:
            report_logger.print_error("FAIL: No present WLAN clients are available for association validation")
            return
        for client in clients:
            if not client_utils.remove_and_connect_client(initialize, client, original_ssid, target_password):
                report_logger.print_error(f"FAIL: {client} failed to connect using the persisted passphrase")
                continue
            if client_utils.verify_client_association(initialize, client):
                report_logger.print_success(f"PASS: {client} connected and associated using the persisted passphrase")
    except Exception as error:
        report_logger.print_error(f"FAIL: Fronthaul passphrase persistence test failed: {error}")
    finally:
        if update_attempted and original_ssid is not None and original_password is not None:
            try:
                report_logger.print_step("STEP 7: Restore the original passphrase and verify database and client connectivity")
                initialize.set_fronthaul_password("controller", original_password, "gui")
                time.sleep(10)
                restoration_valid = True
                try:
                    restored_ssid, restored_password = initialize.get_fronthaul_credentials("controller", "cli")
                    if ( str(restored_ssid).strip() != original_ssid or str(restored_password).strip() != original_password ):
                        report_logger.print_error("FAIL: Original credentials were not restored in the Controller OneWifiMesh database")
                        restoration_valid = False
                except Exception as error:
                    report_logger.print_error(f"FAIL: Could not read restored Controller credentials: {error}")
                    restoration_valid = False
                if restoration_valid:
                    report_logger.print_success("PASS: Original credentials restored in the Controller OneWifiMesh database")
                    clients = [ client for client in device_utils.get_enabled_clients(initialize) if initialize.read_from_database(client, "device_present") ]
                    if not clients:
                        report_logger.print_error("FAIL: No present WLAN clients were available to reconnect to restored credentials")
                    for client in clients:
                        if not client_utils.remove_and_connect_client(initialize, client, original_ssid, original_password):
                            report_logger.print_error(f"FAIL: {client} could not reconnect using the restored passphrase")
                        else:
                            client_utils.verify_client_association(initialize, client)
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not restore the original passphrase: {error}")
        report_logger.print_test("Exiting test_em_fronthaul_passphrase_persistence_after_reboot")
