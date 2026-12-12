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
from itertools import cycle
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
from rdkbmeshzap.common_utils import recovery_utils, report_logger
from wifi_security_utils import (
    common_setup,
    build_bssid_db,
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
             device_and_radio_mapping, ssid, password) = common_setup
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
            
            step_index += 1
            report_logger.print_step(f"STEP {step_index}: Verifying that the security mode has been set correctly")
            try:
                security_mode = initialize.get_security_mode("controller")
                if security_mode != "WPA3 Personal":
                    report_logger.print_error(f"FAIL: Security mode verification failed. Expected: 'WPA3 Personal', Actual: '{security_mode}'")
                    return
                report_logger.print_success(f"PASS: Security mode verified successfully: {security_mode}")
            except Exception as e:
                report_logger.print_error(f"FAIL: Failed to get security mode: {e}")
                return

        step_index += 1
        report_logger.print_step(f"STEP {step_index}: getting available extender devices")
        extenders_available = [key for key in device_and_radio_mapping if "extender" in key]
        if not extenders_available:
            report_logger.print_error("FAIL: no extender devices found, cannot run agent reboot test")
            return
        report_logger.print_success(f"PASS: Found available extender devices: {extenders_available}")

        # step_index += 1
        # sub_step_index = 0
        # report_logger.print_step(f"STEP {step_index}: Verifying security mode propagation on each Device")
        # for device, radio_info in device_and_radio_mapping.items():
        #     for radio_type, bssid in list(radio_info.items()):
        #         sub_step_index += 1
        #         report_logger.print_step(f"STEP {step_index}.{sub_step_index}: [verify] Verifying {security_mode_to_verify} on {device} ({radio_type}) {bssid}")
        #         if not verify_security_mode_propagation(initialize, radio_type, bssid, security_mode_to_verify, wifi_client_device):
        #             device_and_radio_mapping[device].pop(radio_type, None)
        #         if device == "controller":
        #             device_and_radio_mapping[device].pop(radio_type, None)
        # report_logger.print_info(f"Remaining devices after verification: {device_and_radio_mapping}")
        # for device in list(device_and_radio_mapping):
        #     if not device_and_radio_mapping[device]:
        #         device_and_radio_mapping.pop(device, None)
        # report_logger.print_info(f"Final list of devices after cleanup: {device_and_radio_mapping}")
        # if not device_and_radio_mapping:
        #     report_logger.print_error("FAIL: No devices remaining after initial security mode verification")
        #     return
    
        step_index += 1
        # sub_step_index = 0
        report_logger.print_step(f"STEP {step_index}: Reboot all Extenders")
        pre_reboot_boot_ids = {
            extender: initialize.get_device_boot_id(extender, method="cli")
            for extender in device_and_radio_mapping.keys()
        }
        report_logger.print_info(f"Pre-reboot boot IDs: {pre_reboot_boot_ids}")
        cycle_start = time.monotonic()
        reboot_errors = {}
        with ThreadPoolExecutor(max_workers=len(device_and_radio_mapping)) as executor:
            reboot_futures = {
                executor.submit(initialize.reboot_device, extender, method="cli"): extender
                for extender in device_and_radio_mapping.keys()
            }
            for future in as_completed(reboot_futures):
                extender = reboot_futures[future]
                try:
                    future.result()
                except Exception as error:
                    reboot_errors[extender] = error
        for extender, radio_info in list(device_and_radio_mapping.items()):
            if extender in reboot_errors:
                device_and_radio_mapping.pop(extender, None)
                report_logger.print_error(f"FAIL: reboot failed for {extender}")
        if not device_and_radio_mapping:
            report_logger.print_error("FAIL: No devices remaining due to reboot failures")
            return

        step_index += 1
        report_logger.print_step(f"STEP {step_index}: Recover Extenders concurrently")
        recovery_times = {}
        threads = []
        for extender in device_and_radio_mapping.keys():
            thread = threading.Thread(
                # Recover each extender within the configured KPI window.
                target=recovery_utils.recover_device,
                kwargs={
                    "initialize": initialize,
                    "device": extender,
                    "started_at": cycle_start,
                    "results": recovery_times,
                    "recovery_type": "agent",
                    "pre_reboot_boot_id": pre_reboot_boot_ids[extender],
                },
                name=f"recover-{extender}",
            )
            threads.append(thread)
            thread.start()
        for thread in threads:
            thread.join()

        # Collect Extenders that recovered and remain reachable.
        for extender in device_and_radio_mapping.keys():
            result = recovery_times.get(extender)
            if isinstance(result, BaseException):
                device_and_radio_mapping.pop(extender, None)
                continue
            if result is False:
                device_and_radio_mapping.pop(extender, None)
                continue
            if result is None:
                device_and_radio_mapping.pop(extender, None)
                report_logger.print_error(f"FAIL: {extender}: recovery result is unavailable")
                continue
            if not initialize.is_device_alive(extender):
                device_and_radio_mapping.pop(extender, None)
                report_logger.print_error(f"FAIL: {extender}: not reachable after reboot")
                continue
        if not device_and_radio_mapping:
            report_logger.print_error("FAIL: No extenders recovered successfully")
            return
        report_logger.print_success(f"PASS: Reachable extenders: {list(device_and_radio_mapping.keys())}")


        step_index += 1
        sub_step_index = 0
        report_logger.print_step(f"STEP {step_index}: Verifying security mode persistence on each Device")
        for device, radio_info in device_and_radio_mapping.items():
            for radio_type, bssid in list(radio_info.items()):
                sub_step_index += 1
                report_logger.print_step(f"STEP {step_index}.{sub_step_index}: [verify] Verifying {security_mode_to_verify} on {device} ({radio_type}) {bssid}")
                if not verify_security_mode_propagation(initialize, radio_type, bssid, security_mode_to_verify, wifi_client_device):
                    device_and_radio_mapping[device].pop(radio_type, None)
                if device == "controller":
                    device_and_radio_mapping[device].pop(radio_type, None)
        report_logger.print_info(f"Remaining devices after verification: {device_and_radio_mapping}")
        for device in list(device_and_radio_mapping):
            if not device_and_radio_mapping[device]:
                device_and_radio_mapping.pop(device, None)
        report_logger.print_info(f"Final list of devices after cleanup: {device_and_radio_mapping}")
        if not device_and_radio_mapping:
            report_logger.print_error("FAIL: No devices security mode verified successfully after reboot")
            return

    finally:
        report_logger.print_test("Exiting test_wifi_security_wpa3_personal_agent_reboot")
