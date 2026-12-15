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
from rdkbmeshzap.common_utils.multi_ap_configuration_utils import *

MLD_LINK_STATE_TIMEOUT_SEC = 60
MLD_LINK_STATE_POLL_INTERVAL_SEC = 5


def wait_for_mld_link_state(initialize, expected_link_count):
    deadline = time.monotonic() + MLD_LINK_STATE_TIMEOUT_SEC
    while True:
        if get_mld_link_present(initialize, "controller", expected_link_count=expected_link_count):
            return True
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        time.sleep(min(MLD_LINK_STATE_POLL_INTERVAL_SEC, remaining))


def test_em_fronthaul_profile_enable_disable(initialize):
    """Verify the fronthaul profile state and validate client connectivity when available."""
    report_logger.print_test("Entering test_em_fronthaul_profile_enable_disable")
    profile_may_need_restore = False
    original_ssid = None
    original_password = None
    client = None
    try:
        extenders = device_utils.get_enabled_extenders(initialize)
        if extenders:
            report_logger.print_info(f"INFO: Enabled Extenders: {extenders}")
        else:
            report_logger.print_info("INFO: No enabled Extenders; running Controller-only profile validation")
        report_logger.print_step("STEP 1: Verify the baseline MLD state and read the original credentials")
        if not get_mld_link_present(initialize, "controller"):
            report_logger.print_error(f"FAIL: Controller does not report all {EXPECTED_MLD_LINK_COUNT} MLD links at baseline")
            return
        report_logger.print_success(f"PASS: Controller reports all {EXPECTED_MLD_LINK_COUNT} MLD links at baseline")
        original_ssid, original_password = initialize.get_fronthaul_credentials("controller", "cli")
        original_ssid = str(original_ssid).strip()
        original_password = str(original_password).strip()
        if not original_ssid or not original_password:
            report_logger.print_error("FAIL: Could not read the original fronthaul credentials")
            return
        report_logger.print_step("STEP 2: Select a present WLAN client for reconnection validation")
        eligible_devices = {"controller"} | set(extenders)
        present_clients = [candidate for candidate in device_utils.get_enabled_clients(initialize) if initialize.read_from_database(candidate, "device_present") and candidate.rsplit("_wlan_client_", 1)[0] in eligible_devices]
        if not present_clients:
            if extenders:
                report_logger.print_error("FAIL: No present WLAN client is available for reconnection validation")
                return
            report_logger.print_info("INFO: No present Controller WLAN client; skipping client reconnection validation")
        else:
            client = present_clients[0]
            report_logger.print_info(f"INFO: Selected present WLAN client: {client}")
        report_logger.print_step("STEP 3: Disable the fronthaul profile through the GUI")
        profile_may_need_restore = True
        try:
            profile_disabled = initialize.set_fronthaul_network_state("controller", PROFILE_NAME, enable=False, method="gui")
        except Exception as error:
            report_logger.print_error(f"FAIL: Could not disable the fronthaul profile: {error}")
            return
        if not profile_disabled:
            report_logger.print_error("FAIL: GUI did not apply the disabled fronthaul profile state")
            return
        report_logger.print_success("PASS: GUI applied the disabled fronthaul profile state")

        report_logger.print_step("STEP 4: Verify the Controller MLD status is disabled")
        report_logger.print_info(f"INFO: Waiting up to {MLD_LINK_STATE_TIMEOUT_SEC} seconds for Controller MLD links to disable")
        if not wait_for_mld_link_state(initialize, expected_link_count=0):
            report_logger.print_error(f"FAIL: Controller still reports MLD links after {MLD_LINK_STATE_TIMEOUT_SEC} seconds")
            return
        report_logger.print_success("PASS: Controller reports no MLD links while disabled")
    except Exception as error:
        report_logger.print_error(f"FAIL: Fronthaul profile enable/disable test failed: {error}")
    finally:
        if profile_may_need_restore:
            report_logger.print_step("STEP 5: Restore the fronthaul profile and verify MLD state")
            try:
                profile_enabled = initialize.set_fronthaul_network_state("controller", PROFILE_NAME, enable=True, method="gui")
                if profile_enabled:
                    report_logger.print_success("PASS: GUI applied the enabled fronthaul profile state")
                else:
                    report_logger.print_error("FAIL: GUI did not apply the enabled fronthaul profile state")
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not restore the fronthaul profile: {error}")
            report_logger.print_info(f"INFO: Waiting up to {MLD_LINK_STATE_TIMEOUT_SEC} seconds for Controller MLD links to restore")
            try:
                if not wait_for_mld_link_state(initialize, expected_link_count=EXPECTED_MLD_LINK_COUNT):
                    report_logger.print_error(f"FAIL: Controller did not report all {EXPECTED_MLD_LINK_COUNT} MLD links after {MLD_LINK_STATE_TIMEOUT_SEC} seconds")
                else:
                    report_logger.print_success(f"PASS: Controller reports all {EXPECTED_MLD_LINK_COUNT} MLD links after restoration")
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not verify restored Controller MLD links: {error}")
            if client and original_ssid and original_password:
                report_logger.print_step("STEP 6: Reconnect the WLAN client using the original credentials")
                try:
                    if not client_utils.remove_and_connect_client( initialize, client, original_ssid, original_password ):
                        report_logger.print_error(f"FAIL: {client} could not reconnect using the original credentials")
                    elif client_utils.verify_client_association(initialize, client):
                        report_logger.print_success(f"PASS: {client} reconnected and association was verified")
                except Exception as error:
                    report_logger.print_error(f"FAIL: Could not reconnect {client}: {error}")
        report_logger.print_test("Exiting test_em_fronthaul_profile_enable_disable")
