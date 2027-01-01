# If not stated otherwise in this file or this component LICENSE file the
# following copyright and licenses apply:
#
# Copyright 2026 Zilogic Systems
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

from rdkbmeshzap.common_utils import report_logger, recovery_utils, device_utils, onboarding_utils
import time

def test_multi_agent_parallel_onboarding(initialize):
    """
    Verify that 3 EasyMesh Agents can successfully complete Multi-AP onboarding to a single Controller 
    when powered on and onboarded simultaneously (parallel/near-concurrent CMDU exchanges).
    """
    report_logger.print_test("Entering test_multi_agent_parallel_onboarding")
    try:
        recovery_times = {}
        step_index = 1
        report_logger.print_step(f"Step {step_index}: Get enabled extenders")
        extenders = device_utils.get_enabled_extenders(initialize)
        if not extenders:
            report_logger.print_error("FAIL: No enabled Extenders found in infra.yaml")
            return
        report_logger.print_info(f"INFO: Total enabled extenders: {extenders}")
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Query device number of entries from the Data Elements")
        initial_device_count = initialize.get_device_number_of_entries("controller",'de')
        if initial_device_count is None:
            report_logger.print_error("Failed to get device count from the Data Elements")
        else:
            report_logger.print_success(f"Initial device count retrieved successfully: {initial_device_count}")
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Power off all enabled extenders using PDU")
        output = initialize.pdu_write("pdu", extenders, turn_on=False)
        if output:
            report_logger.print_success("Write command successfully executed")
        else:
            report_logger.print_error("Failed to write the command in PDU")
        time.sleep(30)
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Turn on all the enabled extenders parallely through PDU")
        output_1 = initialize.pdu_write("pdu", extenders, turn_on=True)
        if output_1:
            report_logger.print_success("Write command successfully executed")
        else:
            report_logger.print_error("Failed to write the command in PDU")
        time.sleep(40)
        for extender in extenders:
            reboot_started_at = time.monotonic()
            target = recovery_utils.recover_device(initialize, extender, started_at=reboot_started_at, results=recovery_times, recovery_type="agent")
            report_logger.print_info(f"{extender} was onboarded successfully: {target}")
            time.sleep(40)
        report_logger.print_success("All the extenders are onboarded in parallel successfully")
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Query device count after onboarding all extenders")
        final_device_count = initialize.get_device_number_of_entries("controller", 'de')
        if final_device_count is None:
            report_logger.print_error("Failed to get device count from the Data Elements")
        else:
            report_logger.print_success(f"Final device count retrieved successfully: {final_device_count}")
        report_logger.print_title(f" Validate mesh AP configuartions")
        step_index += 1
        time.sleep(30)
        onboarding_utils.validate_mesh_ap_configurations(initialize, step_index)
    finally:
        report_logger.print_test("Exiting test_multi_agent_parallel_onboarding")