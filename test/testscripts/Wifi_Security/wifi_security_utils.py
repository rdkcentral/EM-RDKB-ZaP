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

import re
import time
from rdkbmeshzap.common_utils import device_utils, report_logger
from rdkbmeshzap.common_utils.client_utils import verify_security_mode
from rdkbmeshzap.common_utils.recovery_utils import recover_device
import pytest
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

NMCLI_SCAN_RETRY_LIMIT = 6

@pytest.fixture(autouse=True)
def common_setup(initialize):
    """
    Syntax: common_setup(initialize)
    Description: Collect common Wi-Fi security test data from the controller,
                 enabled client, and mesh devices.
    Parameters: initialize - Testbed initialization and database interface.
    Yield Value: A tuple containing the controller's current security mode,
                 supported security modes, selected Wi-Fi client device,
                 controller/extender 2.4 GHz and 5 GHz BSSIDs, and the
                 controller SSID and password. Restores the initial controller
                 security mode during teardown if changed.
    Example: common_setup(initialize)
    """
    report_logger.print_info("INFO: getting current security mode")
    current_security_mode = initialize.get_security_mode("controller")
    try:
        report_logger.print_success(f"PASS: Current security mode retrieved successfully: {current_security_mode}")
        report_logger.print_info("INFO: getting supported security modes")
        supported_security_modes = initialize.get_supported_security_modes("controller")
        report_logger.print_success(f"PASS: Supported security modes retrieved successfully: {supported_security_modes}")
        report_logger.print_info("INFO: getting enabled Wi-Fi clients")
        enabled_clients = device_utils.get_enabled_clients(initialize)
        if not enabled_clients:
            raise RuntimeError("No enabled Wi-Fi client devices found")
        report_logger.print_success(f"PASS: Enabled Wi-Fi clients retrieved successfully: {enabled_clients}")
        device_bssids = {}
        report_logger.print_info("INFO: getting test bed BSSIDs")
        for device in initialize.get_testbed_devices():
            if device == "controller" or re.fullmatch(r"extender\d+", device.strip()):
                device_bssids[device] = {
                    "2g_radio_mac": initialize.read_from_database(device, "2g_radio_mac"),
                    "5g_radio_mac": initialize.read_from_database(device, "5g_radio_mac"),
                }
        if not device_bssids:
            raise RuntimeError("No BSSIDs found for test bed devices")
        report_logger.print_success("PASS: BSSIDs for test bed devices retrieved successfully")
        report_logger.print_info("INFO: getting SSID and password from controller")
        ssid = initialize.get_ssid("controller", "2g_ssid_index", 'de')
        password = initialize.get_fronthaul_password("controller", "gui")
        report_logger.print_success(f"PASS: Retrieved SSID: {ssid} and password from controller")
        yield (
            current_security_mode,
            supported_security_modes,
            enabled_clients[0],
            device_bssids,
            ssid,
            password,
        )
    finally:
        report_logger.print_info("INFO: Cleaning up Wi-Fi security test")
        try:
            final_security_mode = initialize.get_security_mode("controller")
        except Exception as error:
            report_logger.print_error(f"FAIL: Failed to get security mode during cleanup: {error}")
            raise
        if final_security_mode != current_security_mode:
            report_logger.print_info("INFO: Reverting security mode to initial value")
            try:
                initialize.set_security_mode("controller", current_security_mode)
                report_logger.print_info(f"INFO: Successfully set security mode to "f"{current_security_mode}")
            except Exception as error:
                report_logger.print_error(f"FAIL: Failed to revert security mode: {error}")
                raise

def security_mode_to_string(security_mode):
    """
    syntax: security_mode_to_string(security_mode)
    Description: convert security mode to string
    parameters: 
        security_mode: wifi security mode
    Returns:
        None    
    """
    if security_mode == "--":
        return "Open"
    if security_mode == "WPA2":
        return "WPA2 Personal"
    if security_mode == "WPA3":
        return "WPA3 Personal"
    if security_mode == "WPA2 WPA3":
        return "WPA3 Transition"

def verify_security_mode_propagation(initialize, bssid, expected_security_mode, wifi_client_device):
    """
    Syntax : verify_security_mode_propagation(initialize, bssid, expected_security_mode, wifi_client_device)
    Description : Verifies the propagation of the expected security mode for the specified BSSID.
    Parameters :
        initialize : Initialization object for interacting with the test bed.
        bssid : The BSSID to verify.
        expected_security_mode : The expected security mode to verify.
        wifi_client_device : The Wi-Fi client device used for scanning.
    Return Value: True if the security mode is verified successfully, False otherwise.
    """
    for attempt in range(1, NMCLI_SCAN_RETRY_LIMIT):
            try:
                nmcli_scan_output = initialize.get_nmcli_scan_output(wifi_client_device)
            except Exception as error:
                if attempt < NMCLI_SCAN_RETRY_LIMIT - 1:
                    report_logger.print_info(f"INFO: exception occurred: {error}.  Retrying({attempt})...")
                    initialize.set_client_radio_state(wifi_client_device,0)
                    time.sleep(3)
                    initialize.set_client_radio_state(wifi_client_device,1)
                    time.sleep(60)
                    continue
                else:
                    report_logger.print_error(f"FAIL: Scan attempt {attempt} failed for {bssid}. Error: {error}")
                    return False
            try:
                result, actual_security_mode = verify_security_mode(nmcli_scan_output,bssid,expected_security_mode)
                if result:
                    report_logger.print_success(f"PASS: security mode verified successfully: {security_mode_to_string(actual_security_mode)}")
                    return True
                elif attempt < NMCLI_SCAN_RETRY_LIMIT - 1:
                    report_logger.print_info(f"INFO: Security mode verification invalid. Retrying({attempt})... ")
                    initialize.set_client_radio_state(wifi_client_device,0)
                    time.sleep(3)
                    initialize.set_client_radio_state(wifi_client_device,1)
                    time.sleep(60)
                    continue
                else:
                    report_logger.print_error(f"FAIL: security mode verification failed for the bssid {bssid}. Expected: {security_mode_to_string(expected_security_mode)}, Actual: {security_mode_to_string(actual_security_mode)}")
                    return False
            except Exception as error:
                if attempt < NMCLI_SCAN_RETRY_LIMIT - 1:
                    report_logger.print_info(f"INFO: exception occurred: {error}. Retrying({attempt})...")
                    initialize.set_client_radio_state(wifi_client_device,0)
                    time.sleep(3)
                    initialize.set_client_radio_state(wifi_client_device,1)
                    time.sleep(60)
                    continue
                else:
                    report_logger.print_error(f"FAIL: Failed to verify security mode for the bssid {bssid} after {NMCLI_SCAN_RETRY_LIMIT - 1} attempts: {error}")
                    return False

def reboot_and_recover_device(initialize, device, recovery_type):
    """
    syntax: reboot_and_recover_device(initialize, device)
    Description: Reboots the specified  device and waits for it to recover.
    parameters:
        initialize: The initialization object used to interact with the device.
        device: The device to reboot and recover.
        recovery_type: The type of recovery to perform after reboot.
    Returns:
        True if the device successfully rebooted and successfully recovers after reboot, False otherwise.
    """
    recovery_result = {}
    cycle_start = time.monotonic()
    try:
        pre_reboot_boot_id = initialize.get_device_boot_id("controller", method="cli")
        initialize.reboot_device(device,method = "cli")
        report_logger.print_success(f"PASS: Successfully rebooted the device : {device}")
    except Exception as e:
        report_logger.print_error(f"FAIL: Failed to reboot the device : {device}: {e}")
        return False
    report_logger.print_info(f"INFO: Waiting for the device {device} to recover")
    time.sleep(30)
    try:
        recover_status = recover_device(initialize, device, cycle_start, recovery_result, recovery_type, pre_reboot_boot_id=pre_reboot_boot_id)
    except Exception as e:
        report_logger.print_error(f"FAIL: Failed to recover the device: {e}")
        return False
    if isinstance(recover_status, Exception) or not recover_status:
        report_logger.print_error(f"FAIL: {device} recovery failed.")
        return False
    else:
        report_logger.print_success(f"PASS: {device} successfully rebooted and recovered after reboot.")
        return True

def perform_security_mode_propagation_check(initialize, device_and_radio_mapping, security_mode_to_verify, wifi_client_device):
    """
    syntax: perform_security_mode_propagation_checkinitialize, device_and_radio_mapping, security_mode_to_verify, wifi_client_device)
    Description: Performs a security mode propagation check on the devices and radios specified in the mapping.
    parameters:
        initialize: The initialization object used to interact with devices.
        device_and_radio_mapping: A dictionary containing devices and their associated radios and BSSIDs.
        security_mode_to_verify: the wifi security mode we used to set
        wifi_client_device: wifi client device, which perform wifi scanning
    Returns:
        None
    """
    for device, radio_info in device_and_radio_mapping.items():
        for radio_type, bssid in list(radio_info.items()):
            report_logger.print_info(f"INFO: Verifying {security_mode_to_string(security_mode_to_verify)} security on {device} ({radio_type}) {bssid}")
            if not verify_security_mode_propagation(initialize, bssid, security_mode_to_verify, wifi_client_device):
                device_and_radio_mapping[device].pop(radio_type, None)
    for device in list(device_and_radio_mapping):
        if not device_and_radio_mapping[device]:
            device_and_radio_mapping.pop(device, None)

def perform_device_reboot(initialize, device_and_radio_mapping):
    """
    syntax: perform_device_reboot(initialize, device_and_radio_mapping)
    Description: Reboots all devices specified in the device_and_radio_mapping.
    parameters:
        initialize: The initialization object used to interact with devices.
        device_and_radio_mapping: A dictionary containing devices and their associated radios and BSSIDs.
    Returns:
        None
    """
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
    for extender, _ in list(device_and_radio_mapping.items()):
        if extender in reboot_errors:
            device_and_radio_mapping.pop(extender, None)
            report_logger.print_error(f"FAIL: reboot failed for {extender}")

def perform_device_recovery(initialize, device_and_radio_mapping, pre_reboot_boot_ids, cycle_start, recovery_type="agent"):
    """
    syntax: perform_device_recovery(initialize, device_and_radio_mapping, pre_reboot_boot_ids, cycle_start)
    Description: Recovers all devices specified in the device_and_radio_mapping concurrently.
    parameters:
        initialize: The initialization object used to interact with devices.
        device_and_radio_mapping: A dictionary containing devices and their associated radios and BSSIDs.
        pre_reboot_boot_ids: A dictionary containing pre-reboot boot IDs for each device.
        cycle_start: The start time of the reboot cycle.
        recovery_type: The type of recovery to perform, default is "agent".
    Returns:
        None
    """
    recovery_times = {}
    threads = []
    for extender in device_and_radio_mapping.keys():
        thread = threading.Thread(
            # Recover each extender within the configured KPI window.
            target=recover_device,
            kwargs={
                "initialize": initialize,
                "device": extender,
                "started_at": cycle_start,
                "results": recovery_times,
                "recovery_type": recovery_type,
                "pre_reboot_boot_id": pre_reboot_boot_ids[extender],
            },
            name=f"recover-{extender}",
        )
        threads.append(thread)
        thread.start()
    for thread in threads:
        thread.join()
    # Collect Extenders that recovered and remain reachable.
    for extender in list(device_and_radio_mapping.keys()):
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