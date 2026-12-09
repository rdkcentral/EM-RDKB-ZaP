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

def test_em_fronthaul_profile_enable_disable(initialize):
    """Verify the fronthaul MLD state, restored links, and client connectivity."""
    report_logger.print_test("Entering test_em_fronthaul_profile_enable_disable")
    profile_may_need_restore = False
    original_ssid = None
    original_password = None
    client = None
    try:
        report_logger.print_step("STEP 1: Verify the baseline MLD state and read the original credentials")
        if not initialize.get_mld_status("controller"):
            report_logger.print_error("FAIL: Controller fronthaul MLD is not enabled at baseline")
            return
        report_logger.print_success("PASS: Controller fronthaul MLD is enabled at baseline")
        original_ssid, original_password = initialize.get_fronthaul_credentials("controller", "cli")
        original_ssid = str(original_ssid).strip()
        original_password = str(original_password).strip()
        if not original_ssid or not original_password:
            report_logger.print_error("FAIL: Could not read the original fronthaul credentials")
            return
        report_logger.print_step("STEP 2: Select a present WLAN client for reconnection validation")
        present_clients = [
            candidate
            for candidate in device_utils.get_enabled_clients(initialize)
            if initialize.read_from_database(candidate, "device_present")
        ]
        if not present_clients:
            report_logger.print_error("FAIL: No present WLAN client is available for reconnection validation")
            return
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
        time.sleep(10)
        if initialize.get_mld_status("controller"):
            report_logger.print_error("FAIL: Controller MLD is still enabled after disabling the fronthaul profile")
            return
        report_logger.print_success("PASS: Controller MLD is disabled")
        link_ids_match, disabled_link_ids = compare_mld_link_ids(
            initialize, "controller", set()
        )
        if not link_ids_match:
            report_logger.print_error(
                f"FAIL: Expected no MLD link IDs while the fronthaul profile is disabled, "
                f"found {sorted(disabled_link_ids)}"
            )
            return
        report_logger.print_success("PASS: Controller reports no MLD link IDs while disabled")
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
            time.sleep(10)
            try:
                if not initialize.get_mld_status("controller"):
                    report_logger.print_error("FAIL: Controller MLD is not enabled after restoring the fronthaul profile")
                else:
                    report_logger.print_success("PASS: Controller MLD is enabled after restoration")
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not verify restored Controller MLD status: {error}")

            try:
                link_ids_match, restored_link_ids = compare_mld_link_ids(
                    initialize, "controller", EXPECTED_MLD_LINK_IDS
                )
                if not link_ids_match:
                    report_logger.print_error(f"FAIL: Expected restored MLD link IDs {sorted(EXPECTED_MLD_LINK_IDS)}, found {sorted(restored_link_ids)}")
                else:
                    report_logger.print_success(f"PASS: Restored MLD link IDs are {sorted(restored_link_ids)}")
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not verify restored MLD link IDs: {error}")
            if client and original_ssid and original_password:
                report_logger.print_step("STEP 6: Reconnect the WLAN client using the original credentials")
                try:
                    if not client_utils.remove_and_connect_client(
                        initialize, client, original_ssid, original_password
                    ):
                        report_logger.print_error(f"FAIL: {client} could not reconnect using the original credentials")
                    elif not client_utils.verify_client_association(initialize, client):
                        report_logger.print_error(f"FAIL: {client} association could not be verified after restoration")
                    else:
                        report_logger.print_success(f"PASS: {client} reconnected and association was verified")
                except Exception as error:
                    report_logger.print_error(f"FAIL: Could not reconnect {client}: {error}")
        report_logger.print_test("Exiting test_em_fronthaul_profile_enable_disable")
