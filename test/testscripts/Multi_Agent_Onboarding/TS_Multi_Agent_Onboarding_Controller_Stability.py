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

from rdkbmeshzap.common_utils import report_logger,onboarding_utils
import time

def test_multi_agent_onboarding_controller_stability(initialize):
    """
    Verify that the Controller onboards 3 Agents (sequential or parallel) without crashing, hanging, or triggering an unintended service/process restart.
    """
    report_logger.print_test("Entering test_multi_agent_onboarding_controller_stability")
    try:
        step_index = 1
        report_logger.print_step(f"Step {step_index}: Record baseline process PID and uptime of the controller before onboarding the agents.")
        step_passed = True
        baseline_uptime = initialize.get_device_uptime("controller")
        if baseline_uptime is None:
            report_logger.print_error("Failed to retrieve baseline uptime of the controller.")
            step_passed = False
        else: 
            report_logger.print_info(f"Baseline uptime of the controller: {baseline_uptime} seconds.")
        baseline_pid = initialize.get_process_id("controller","onewifi_em_ctrl")
        if baseline_pid is None:
            report_logger.print_error("Failed to retrieve baseline PID of the controller.")
            step_passed = False
        else:
            report_logger.print_info(f"Baseline PID of the controller: {baseline_pid}.")
        if step_passed:
            report_logger.print_success("Baseline process PID and uptime of the controller recorded successfully.")
        else:
            report_logger.print_error("Failed to record baseline process PID and uptime of the controller.")
        report_logger.print_title(" Onboard all 3 Agents to the Controller.")
        step_index = onboarding_utils.perform_onboarding_and_verify(initialize,onboarding_type="sequential", step_index=step_index)
        step_index += 1
        time.sleep(30)
        report_logger.print_step(f"Step {step_index}: Re-Check the controller PID and uptime after onboarding of all 3 extenders completes. And compare with baseline uptime and PID")
        step_passed = True
        uptime = initialize.get_device_uptime("controller")
        if uptime is not None and uptime > baseline_uptime:
            report_logger.print_success(f"PASS: Controller uptime increased from {baseline_uptime} to {uptime} seconds.")
        else:
            report_logger.print_error(f"Controller uptime validation failed. Baseline: {baseline_uptime}, Current: {uptime}")
            step_passed = False
        time.sleep(10)
        pid = initialize.get_process_id("controller", "onewifi_em_ctrl")
        if pid == baseline_pid:
            report_logger.print_success("PASS: PID of the controller has not changed.")
        else:
            report_logger.print_error(f"PID of the controller has changed: {pid}.")
            step_passed = False
        if step_passed:
            report_logger.print_success("PID unchanged and uptime continuously increasing.")
        else:
            report_logger.print_error("PID changed or uptime not increasing.")
        time.sleep(10)
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Confirm Controller remains responsive to data-model queries throughout and after onboarding by running device count")
        device_count = initialize.get_device_number_of_entries("controller", 'de')
        if device_count is not None:
            report_logger.print_success(f"Controller is responsive to data-model queries. Device count: {device_count}.")
        else:
            report_logger.print_error("Controller is not responsive to data-model queries.")
        step_index += 1
        report_logger.print_title("Validate the mesh AP configurations after onboarding of all 3 extenders completes.")
        onboarding_utils.validate_mesh_ap_configurations(initialize, step_index)
    finally:
        report_logger.print_test("Exiting test_multi_agent_onboarding_controller_stability")