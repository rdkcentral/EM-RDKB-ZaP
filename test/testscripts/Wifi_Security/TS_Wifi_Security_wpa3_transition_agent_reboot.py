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
from rdkbmeshzap.common_utils.client_utils import *
import time
from wifi_security_utils import *

def test_wifi_security_wpa3_transition_agent_reboot(initialize, common_setup):
    """
    Test case for verifying WPA3 transition security propagation.
    """
    step_index = 0
    security_mode_to_verify = "WPA2 WPA3"
    report_logger.print_test(f"Entering test_wifi_security_wpa3_transition_agent_reboot")
    try:
        try:
            (initial_security_mode, supported_sec_modes, wifi_client_device,
             device_bssids) = common_setup
        except Exception as error:
            report_logger.print_error(f"FAIL: Failed to unpack Wi-Fi security test setup: {error}")
            return
        if initial_security_mode == "WPA3 Transition":
            report_logger.print_info("INFO: Security mode is already WPA3 Transition.")
        else:
            if "WPA3 Transition" not in supported_sec_modes:
                report_logger.print_info("INFO: WPA3 Transition security is not supported, skipping the test")
                return
            else:
                report_logger.print_info("INFO: WPA3 Transition security is supported")
            step_index += 1
            report_logger.print_step(f"STEP {step_index}: setting security mode to : WPA3 Transition")
            try:
                initialize.set_security_mode("controller", "WPA3 Transition")
                report_logger.print_success(f"PASS: Successfully set security mode to WPA3 Transition")
            except Exception as e:
                report_logger.print_error(f"FAIL: Failed to set security mode: {e}")
                return
        step_index += 1
        report_logger.print_step(f"STEP {step_index}: Verifying security mode propagation for WPA3 Transition security")
        verified_bssid = verify_security_mode_propagation(initialize, device_bssids, security_mode_to_verify, wifi_client_device, step_index)
        if not verified_bssid:
            report_logger.print_error("FAIL: no devices updated with WPA3 Transition security mode.")
            return
        else:
            step_index += 1
            report_logger.print_step(f"STEP {step_index}: Connecting Wi-Fi client to WPA3 Transition network")
            connection_status, connected_devices = connect_client_to_bssid(initialize, wifi_client_device, verified_bssid, step_index, connect_to_all_bssids = False)
            extender_device = next((connected_device for connected_device in connected_devices if connected_device.startswith("extender")),None)
            if extender_device:
                step_index += 1
                report_logger.print_info(f"INFO: Selected {extender_device} to verify security mode {security_mode_to_verify} persistence after reboot")
                report_logger.print_step(f"STEP {step_index}: Rebooting and Recovering the agent device : {extender_device}")
                reboot_and_recovery_status = reboot_and_recover_device(initialize, extender_device, recovery_type="agent")
                if not reboot_and_recovery_status:
                    return
                else:
                    step_index += 1
                    report_logger.print_step(f"STEP {step_index}: verifying security mode persistence after reboot in {extender_device}")
                    security_mode_verified = verify_security_mode_propagation(initialize, {extender_device: device_bssids[extender_device]}, security_mode_to_verify, wifi_client_device, step_index)
                    if not security_mode_verified:
                        report_logger.print_error(f"FAIL: Security mode persistence verification failed for {extender_device} after reboot.")
                        return
                    else:
                        report_logger.print_success(f"PASS: Security mode persistence verified for {extender_device} after reboot.")
                    step_index += 1
                    report_logger.print_step(f"STEP {step_index}: connecting Wi-Fi client to {extender_device} after reboot")
                    connection_status, connected_devices = connect_client_to_bssid(initialize, wifi_client_device, {extender_device: device_bssids[extender_device]}, step_index)
                    if not connection_status:
                        report_logger.print_error(f"FAIL: Failed to connect Wi-Fi client to {extender_device} after reboot.")
                        return
                    else:
                        report_logger.print_success(f"PASS: Wi-Fi client successfully connected to {extender_device} after reboot.")
                        return
            else:
                report_logger.print_error(f"FAIL: not able to connect any extender device, cannot run reboot test")
                return
    finally:
        report_logger.print_test("Exiting test_wifi_security_wpa3_transition_agent_reboot")