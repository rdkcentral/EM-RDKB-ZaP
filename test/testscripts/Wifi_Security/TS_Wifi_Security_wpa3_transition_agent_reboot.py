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
import pytest
import time
from rdkbmeshzap.common_utils import report_logger
from wifi_security_utils import (
    common_setup,
    perform_device_reboot,
    perform_device_recovery,
    perform_security_mode_propagation_check, security_mode_to_string
)

def test_wifi_security_wpa3_transition_agent_reboot(initialize, common_setup):
    """
    Test case for verifying WPA3 Transition security propagation.
    """
    pre_reboot_boot_ids = None
    cycle_start = None
    step_index = 0
    security_mode_to_verify = "WPA2 WPA3"
    report_logger.print_test("Entering test_wifi_security_wpa3_transition_agent_reboot")
    try:
        try:
            (initial_security_mode, supported_sec_modes, wifi_client_device,
             device_and_radio_mapping, ssid, password) = common_setup
        except Exception as error:
            report_logger.print_error(f"FAIL: Failed to unpack Wi-Fi security test setup: {error}")
            return
        if initial_security_mode == "WPA3 Transition":
            report_logger.print_info("INFO: Security mode is already WPA3 Transition.")
        else:
            if "WPA3 Transition" not in supported_sec_modes:
                report_logger.print_info("INFO: WPA3 Transition security is not supported, skipping the test")
                pytest.skip("invalid security mode")
            else:
                report_logger.print_info("INFO: WPA3 Transition security is supported")

            step_index += 1
            report_logger.print_step(f"STEP {step_index}: setting security mode to : WPA3 Transition")
            try:
                initialize.set_security_mode("controller", "WPA3 Transition")
                report_logger.print_success("PASS: Successfully set security mode to WPA3 Transition")
            except Exception as e:
                report_logger.print_error(f"FAIL: Failed to set security mode: {e}")
                return
            
            step_index += 1
            report_logger.print_step(f"STEP {step_index}: Verifying that the security mode has been set correctly")
            try:
                security_mode = initialize.get_security_mode("controller")
                if security_mode != "WPA3 Transition":
                    report_logger.print_error(f"FAIL: Security mode verification failed. Expected: 'WPA3 Transition', Actual: '{security_mode}'")
                    return
                report_logger.print_success(f"PASS: Security mode verified successfully: {security_mode}")
            except Exception as e:
                report_logger.print_error(f"FAIL: Failed to get security mode: {e}")
                return

        step_index += 1
        report_logger.print_step(f"STEP {step_index}: getting available extender devices")
        extenders_available = [device for device in device_and_radio_mapping if "extender" in device]
        if not extenders_available:
            report_logger.print_error("FAIL: no extender devices found, cannot run agent reboot test")
            return
        report_logger.print_success(f"PASS: Found available extender devices: {extenders_available}")

        step_index += 1
        report_logger.print_step(f"STEP {step_index}: Verifying security mode propagation on each Device")
        time.sleep(60)
        perform_security_mode_propagation_check(initialize, device_and_radio_mapping, security_mode_to_verify, wifi_client_device)
        device_and_radio_mapping.pop("controller", None)
        if not device_and_radio_mapping:
            report_logger.print_error(f"FAIL: None of the Extenders are updated with security mode : {security_mode_to_string(security_mode_to_verify)}")
            return
    
        step_index += 1
        report_logger.print_step(f"STEP {step_index}: Reboot all Extenders")
        pre_reboot_boot_ids = {
            extender: initialize.get_device_boot_id(extender, method="cli")
            for extender in device_and_radio_mapping.keys()
        }
        report_logger.print_info(f"Pre-reboot boot IDs: {pre_reboot_boot_ids}")
        cycle_start = time.monotonic()
        perform_device_reboot(initialize, device_and_radio_mapping)
        if not device_and_radio_mapping:
            report_logger.print_error("FAIL: No devices remaining due to reboot failures")
            return
        time.sleep(30)
        step_index += 1
        report_logger.print_step(f"STEP {step_index}: Recover Extenders after reboot")
        perform_device_recovery(initialize, device_and_radio_mapping, pre_reboot_boot_ids, cycle_start)
        if not device_and_radio_mapping:
            report_logger.print_error("FAIL: No extenders recovered successfully")
            return
        report_logger.print_success(f"PASS: Reachable extenders after reboot: {list(device_and_radio_mapping.keys())}")

        step_index += 1
        report_logger.print_step(f"STEP {step_index}: Verifying security mode persistence on each Device")
        perform_security_mode_propagation_check(initialize, device_and_radio_mapping, security_mode_to_verify, wifi_client_device)
        if not device_and_radio_mapping:
            report_logger.print_error("FAIL: No devices security mode verified successfully after reboot")
            return

    finally:
        report_logger.print_test("Exiting test_wifi_security_wpa3_transition_agent_reboot")
