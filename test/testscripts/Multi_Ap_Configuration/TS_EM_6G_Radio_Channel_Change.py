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
from rdkbmeshzap.common_utils.multi_ap_configuration_utils import *
import rdkbmeshzap.common_utils.device_utils as device_utils
from rdkbmeshzap.common_utils import *

def test_em_6g_radio_channel_change(initialize):
    """
    Change the Controller's 6 GHz channel and verify Extender propagation.
    """
    report_logger.print_test("Entering test_em_6g_radio_channel_change")
    capture_started = False
    capture_filename = None
    packet_validation_passed = None
    try:
        report_logger.print_step("STEP 1: Identify enabled Extenders")
        extenders = device_utils.get_enabled_extenders(initialize)
        report_logger.print_info(f"INFO: Enabled Extenders: {extenders}")
        if not extenders:
            report_logger.print_error("FAIL: No enabled Extenders are configured for channel propagation validation")
            return
        report_logger.print_success(f"PASS: Found {len(extenders)} enabled Extender(s)")
        original_channel = get_configuration_parameter(initialize, "controller", "channel_6")
        report_logger.print_info(f"INFO: Original 6 GHz channel: {original_channel}")
        try:
            report_logger.print_step("STEP 2: Verify the baseline channel on all Extenders")
            propagated, observed = wait_for_configuration_propagation( initialize, extenders, "channel_6", original_channel)
            if not propagated:
                report_logger.print_error(f"FAIL: Baseline channel mismatch on Extenders: {observed}")
                return
            report_logger.print_info(f"INFO: Baseline Extender channels: {observed}")
            report_logger.print_success(f"PASS: All Extenders report channel {original_channel}")

            capture_filename = device_utils.start_capture(initialize, "controller", "test_em_6g_radio_channel_change", 3)
            capture_started = True
            report_logger.print_step("STEP 4: Change the Controller's 6 GHz channel")
            selected_channel = set_controller_configuration_parameter(initialize, "channel_6", original_channel)
            report_logger.print_info(f"INFO: Requested channel change from {original_channel} to {selected_channel}")
            controller_updated, observed_channel = wait_for_controller_configuration_update(initialize, "channel_6", selected_channel)
            if not controller_updated:
                report_logger.print_error(f"FAIL: Controller channel mismatch: expected={selected_channel}, observed={observed_channel}")
                return
            report_logger.print_success(f"PASS: Controller reports channel {observed_channel}")
            report_logger.print_info(f"INFO: Checking channel {selected_channel} on Extenders: {extenders}")
            propagated, observed = wait_for_configuration_propagation(initialize, extenders, "channel_6", selected_channel)
            if not propagated:
                report_logger.print_error(f"FAIL: Channel did not propagate to all Extenders: {observed}")
                return
            report_logger.print_info(f"INFO: Updated Extender channels: {observed}")
            report_logger.print_success(f"PASS: All Extenders report channel {selected_channel}")
            report_logger.print_step("STEP 5: Allow time for Extenders to send Operating Channel Reports")
            time.sleep(10)

        finally:
            if capture_started:
                report_logger.print_step("STEP 6: Stop, collect, and validate the packet capture")
                try:
                    capture_path = device_utils.stop_and_collect_capture(initialize, "controller", capture_filename)
                    capture_started = False
                    packet_validation_passed = validate_ieee1905_extender_messages(
                        initialize,
                        {extender: capture_path for extender in extenders},
                        CHANNEL_CHANGE_VALIDATION_MESSAGE_TYPES,
                        CHANNEL_CHANGE_VALIDATION_MESSAGE_TLV_TYPES,
                    )
                except Exception as error:
                    report_logger.print_error(f"FAIL: Could not collect or validate the channel-change capture: {error}")
                    packet_validation_passed = False
            report_logger.print_step("STEP 7: Restore the original 6 GHz channel")
            report_logger.print_info(f"INFO: Restoring Controller and Extenders to channel {original_channel}")
            try:
                restore_controller_configuration_parameter(initialize, "channel_6", original_channel)
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not restore the Controller channel: {error}")
            else:
                controller_restored, observed_channel = wait_for_controller_configuration_update(initialize, "channel_6", original_channel)
                if not controller_restored:
                    report_logger.print_error(f"FAIL: Controller restore mismatch: expected={original_channel}, observed={observed_channel}")
                else:
                    report_logger.print_success(f"PASS: Controller restored to channel {original_channel}")
                    restored, observed = wait_for_configuration_propagation(initialize, extenders, "channel_6", original_channel)
                    if not restored:
                        report_logger.print_error(f"FAIL: Original channel did not propagate to all Extenders: {observed}")
                    else:
                        report_logger.print_info(f"INFO: Restored Extender channels: {observed}")
                        report_logger.print_success(f"PASS: All Extenders restored to channel {original_channel}")
            if packet_validation_passed is False:
                report_logger.print_error( "FAIL: Packet capture validation failed; see message/TLV failures above" )
    finally:
        report_logger.print_test("Exiting test_em_6g_radio_channel_change")
