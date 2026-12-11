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

from rdkbmeshzap.common_utils import report_logger
from wifi_security_utils import (
    common_setup,
    build_bssid_db,
    connect_client_to_bssid,
    get_available_radio_details,
    log_bssid_summary,
    mark_bssid_failed,
    reboot_and_recover_device,
    verify_security_mode_propagation,
)

def test_wifi_security_wpa3_personal_agent_reboot(initialize, common_setup):
    """
    Test case for verifying WPA3 Personal security propagation.
    """
    step_index = 0
    security_mode_to_verify = "WPA3"
    report_logger.print_test("Entering test_wifi_security_wpa3_personal_agent_reboot")
    try:
        try:
            (initial_security_mode, supported_sec_modes, wifi_client_device,
             device_bssids, ssid, password) = common_setup
        except Exception as error:
            report_logger.print_error(f"FAIL: Failed to unpack Wi-Fi security test setup: {error}")
            return
        if initial_security_mode == "WPA3 Personal":
            report_logger.print_info("INFO: Security mode is already WPA3 Personal.")
        else:
            if "WPA3 Personal" not in supported_sec_modes:
                report_logger.print_info("INFO: WPA3 Personal security is not supported, skipping the test")
                return
            else:
                report_logger.print_info("INFO: WPA3 Personal security is supported")
            step_index += 1
            report_logger.print_step(f"STEP {step_index}: setting security mode to : WPA3 Personal")
            try:
                initialize.set_security_mode("controller", "WPA3 Personal")
                report_logger.print_success("PASS: Successfully set security mode to WPA3 Personal")
            except Exception as e:
                report_logger.print_error(f"FAIL: Failed to set security mode: {e}")
                return
            report_logger.print_info("INFO: Verifying that the security mode has been set correctly")
            try:
                security_mode = initialize.get_security_mode("controller")
                if security_mode != "WPA3 Personal":
                    report_logger.print_error(f"FAIL: Security mode verification failed. Expected: 'WPA3 Personal', Actual: '{security_mode}'")
                    return
                report_logger.print_success(f"PASS: Security mode verified successfully: {security_mode}")
            except Exception as e:
                report_logger.print_error(f"FAIL: Failed to get security mode: {e}")
                return

        extender_devices = [device for device in device_bssids if device.startswith("extender")]
        if not extender_devices:
            report_logger.print_error("FAIL: no extender devices found, cannot run agent reboot test")
            return
        extender_bssid_db = build_bssid_db(device_bssids, extender_devices)
        controller_bssid_db = build_bssid_db(device_bssids, ["controller"])

        step_index += 1
        sub_step_index = 0
        report_logger.print_step(f"STEP {step_index}: Verifying security mode propagation on each Device")
        for device, radio_type, bssid in get_available_radio_details(controller_bssid_db):
            sub_step_index += 1
            report_logger.print_step(f"STEP {step_index}.{sub_step_index}: [verify] Verifying {security_mode_to_verify} on {device} ({radio_type}) {bssid}")
            verify_security_mode_propagation(initialize, radio_type, bssid, security_mode_to_verify, wifi_client_device)
            
        for extender, radio_type, bssid in get_available_radio_details(extender_bssid_db):
            sub_step_index += 1
            report_logger.print_step(f"STEP {step_index}.{sub_step_index}: [verify] Verifying {security_mode_to_verify} on {extender} ({radio_type}) {bssid}")
            if not verify_security_mode_propagation(initialize, radio_type, bssid, security_mode_to_verify, wifi_client_device):
                mark_bssid_failed(extender_bssid_db, extender, radio_type, "verify")
        if not get_available_radio_details(extender_bssid_db):
            report_logger.print_error("FAIL: no extender BSSID passed the verify stage, stopping the test")
            return

        step_index += 1
        sub_step_index = 0
        report_logger.print_step(f"STEP {step_index}: Connecting Wi-Fi client to each extender BSSID")
        for extender, radio_type, bssid in get_available_radio_details(extender_bssid_db):
            sub_step_index += 1
            report_logger.print_step(f"STEP {step_index}.{sub_step_index}: [connect] Connecting {wifi_client_device} to {extender} ({radio_type}) {bssid}")
            connection_status = connect_client_to_bssid(initialize, wifi_client_device, ssid, password, radio_type, bssid, step_index)
            if not connection_status:
                mark_bssid_failed(extender_bssid_db, extender, radio_type, "connect")
        if not get_available_radio_details(extender_bssid_db):
            report_logger.print_error("FAIL: no extender BSSID passed the connect stage, stopping the test")
            return

        step_index += 1
        sub_step_index = 0
        report_logger.print_step(f"STEP {step_index}: Rebooting and recovering extenders with pending BSSIDs")
        pending_extenders = {extender for extender, _, _ in get_available_radio_details(extender_bssid_db)}
        for extender in extender_bssid_db:
            if extender not in pending_extenders:
                report_logger.print_info(f"INFO: [reboot] Skipping {extender}, no BSSIDs pending")
                continue
            sub_step_index += 1
            report_logger.print_step(f"STEP {step_index}.{sub_step_index}: [reboot] Rebooting and recovering {extender}")
            if reboot_and_recover_device(initialize, extender, recovery_type="agent"):
                report_logger.print_success(f"PASS: [reboot] {extender} rebooted and recovered")
            else:
                for radio_type, entry in extender_bssid_db[extender].items():
                    if entry["failed_stage"] is None:
                        mark_bssid_failed(extender_bssid_db, extender, radio_type, "reboot")
        if not get_available_radio_details(extender_bssid_db):
            report_logger.print_error("FAIL: no extender recovered after reboot, stopping the test")
            return

        step_index += 1
        sub_step_index = 0
        report_logger.print_step(f"STEP {step_index}: Verifying security mode propagation after reboot on each extender")
        for extender, radio_type, bssid in get_available_radio_details(extender_bssid_db):
            sub_step_index += 1
            report_logger.print_step(f"STEP {step_index}.{sub_step_index}: [verify_after_reboot] Verifying {security_mode_to_verify} on {extender} ({radio_type}) {bssid}")
            if verify_security_mode_propagation(initialize, radio_type, bssid, security_mode_to_verify, wifi_client_device):
                report_logger.print_success(f"PASS: [verify_after_reboot] {extender} ({radio_type}) {bssid} verified {security_mode_to_verify}")
            else:
                mark_bssid_failed(extender_bssid_db, extender, radio_type, "verify_after_reboot")
        if not get_available_radio_details(extender_bssid_db):
            report_logger.print_error("FAIL: no extender BSSID passed the verify after reboot stage, stopping the test")
            return

        step_index += 1
        sub_step_index = 0
        report_logger.print_step(f"STEP {step_index}: Connecting Wi-Fi client to each extender BSSID after reboot")
        for extender, radio_type, bssid in get_available_radio_details(extender_bssid_db):
            sub_step_index += 1
            report_logger.print_step(f"STEP {step_index}.{sub_step_index}: [connect_after_reboot] Connecting {wifi_client_device} to {extender} ({radio_type}) {bssid}")
            connection_status = connect_client_to_bssid(initialize, wifi_client_device, ssid, password, radio_type, bssid, step_index)
            if not connection_status:
                mark_bssid_failed(extender_bssid_db, extender, radio_type, "connect_after_reboot")
        if not get_available_radio_details(extender_bssid_db):
            report_logger.print_error("FAIL: no BSSID passed all stages of the WPA3 Personal agent reboot test")
    finally:
        report_logger.print_test("Exiting test_wifi_security_wpa3_personal_agent_reboot")
