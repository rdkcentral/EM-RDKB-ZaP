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
# # limitations under the License.

import time
import random
from rdkbmeshzap.common_utils import report_logger,device_utils, recovery_utils
recovery_times = {}

def test_multi_agent_onboarding_channel_change_during_onboarding(initialize):
    """
    Verify that when the Controller's operating channel is changed
    while a randomly selected enabled Agent is rebooting and rejoining
    the EasyMesh network, all Agents converge on the updated channel
    and frequency configuration.
    """
    report_logger.print_test("Entering test_multi_agent_onboarding_channel_change_during_onboarding")
    try:
        step_index = 1
        report_logger.print_step(f"Step {step_index}: Retrieve all enabled extenders")
        extenders = device_utils.get_enabled_extenders(initialize)
        report_logger.print_success(f"All enabled extenders are successfully retrieved: {extenders}")
        selected_extender = random.choice(extenders)
        report_logger.print_info(f"Selected Extender: {selected_extender}")
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Record initial channel and frequency for Controller and all enabled extenders for fronthaul and backhaul.")
        radio_bands = {"2.4": "2.4", "5": "5", "6": "6"}
        initial_channel_info = {}
        report_logger.print_title("Initial Channel and Frequency Information for fronthaul")
        for device in ["controller"] + extenders:
            initial_channel_info[device] = {}
            for radio_band, band in radio_bands.items():
                channel = initialize.get_operating_channel(device, band)
                fronthaul_interface = initialize.db_obj.read_from_database(device, "fronthaul_mld_interface")
                frequency = initialize.get_operating_frequency(device, band, fronthaul_interface)
                initial_channel_info[device][radio_band] = {"channel": channel, "frequency": frequency}
                report_logger.print_info(f"INFO: Fronthaul - {device} - {radio_band} GHz: Channel={channel}, Frequency={frequency} MHz")
        time.sleep(10)
        report_logger.print_title("Initial Channel and Frequency Information for backhaul")
        for device in ["controller"] + extenders:
            for radio_band, band in radio_bands.items():
                channel = initialize.get_operating_channel(device, band)
                backhaul_interface = initialize.db_obj.read_from_database(device, "backhaul_mld_interface")
                frequency = initialize.get_operating_frequency(device, band, backhaul_interface)
                initial_channel_info[device][radio_band] = {"channel": channel, "frequency": frequency}
                report_logger.print_info(f"INFO: Backhaul - {device} - {radio_band} GHz: Channel={channel}, Frequency={frequency} MHz")
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Reboot selected Agent: {selected_extender}")
        boot_id = initialize.get_device_boot_id(selected_extender, "cli")
        reboot_started_at = time.monotonic()
        initialize.reboot_device(selected_extender, "cli")
        report_logger.print_info(f"Reboot initiated for {selected_extender}. Boot ID before reboot: {boot_id}")
        step_index += 1
        change_band = initialize.read_from_database("test_parameters", "multi_agent_onboarding", "change_band")
        if change_band not in radio_bands:
            raise ValueError(f"Unsupported change_band configured: {change_band}")
        report_logger.print_step(f"Step {step_index}: Change Controller operating channel in {change_band} GHz band.")
        current_channel = initialize.get_operating_channel("controller", change_band)
        current_frequency = initialize.get_operating_frequency("controller", change_band, fronthaul_interface)
        report_logger.print_info(f"Controller current channel: {current_channel}, frequency: {current_frequency} MHz")
        available_channels = initialize.get_available_channels_for_band("controller", change_band)
        target_channels = [channel for channel in available_channels
            if channel != current_channel]
        if not target_channels:
            raise RuntimeError(f"No alternative channel available for {change_band} GHz.")
        target_channel = target_channels[0]
        priority = 14
        report_logger.print_info(f"Controller target channel: {target_channel}")
        if change_band == "2.4":
            initialize.set_channel_preference_for_2_4_band("controller", current_channel, target_channel, priority)
        elif change_band == "5":
            initialize.set_channel_preference_for_5g_band("controller", current_channel, target_channel, priority)
        elif change_band == "6":
            initialize.set_channel_preference_for_6g_band("controller", current_channel, target_channel, priority)
        report_logger.print_success(f"Channel preference applied successfully: {target_channel}")
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Verify Controller operating channel and frequency after channel change.")
        time.sleep(150)
        controller_channel = initialize.get_operating_channel("controller", change_band)
        controller_frequency = initialize.get_operating_frequency("controller", change_band, fronthaul_interface)
        report_logger.print_info(f"Controller updated channel: {controller_channel}, frequency: {controller_frequency} MHz")
        if controller_channel != target_channel:
            report_logger.print_error(f"Controller channel update failed. Expected: {target_channel}, Actual: {controller_channel}")
        else:
            report_logger.print_success(f"Controller channel updated successfully to: {controller_channel}")
        step_index += 1
        time.sleep(30)
        report_logger.print_step(f"Step {step_index}: Wait for the selected extender to become operational and reconnect to the controller.")
        recovery_utils.recover_device(initialize, selected_extender, started_at=reboot_started_at, results=recovery_times, recovery_type="agent", pre_reboot_boot_id=boot_id)
        time.sleep(30)
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Verify the updated channel and frequency on the selected Agent after it has rejoined the EasyMesh network.")
        channel = initialize.get_operating_channel(selected_extender, change_band)
        frequency = initialize.get_operating_frequency(selected_extender, change_band, fronthaul_interface)
        if channel != controller_channel:
            report_logger.print_error(f"{selected_extender}: Channel mismatch. Controller={controller_channel}, {selected_extender}={channel}")
        else:
            report_logger.print_success(f"{selected_extender}: Channel updated successfully to: {channel}")
        step_index += 1
        time.sleep(30)
        report_logger.print_step(f"Step {step_index}: Verify updated channel and frequency on all enabled Agents for fronthaul and backhaul.")
        final_channel_info = {}
        report_logger.print_title("Verify Final Channel and Frequency Information for fronthaul")
        for device in extenders:
            final_channel_info[device] = {}
            channel = initialize.get_operating_channel(device, change_band)
            frequency = initialize.get_operating_frequency(device, change_band, fronthaul_interface)
            final_channel_info[device][change_band] = {"channel": channel, "frequency": frequency}
            report_logger.print_info(f"INFO: Fronthaul - {device} - {change_band} GHz: Channel={channel}, Frequency={frequency} MHz")
            if channel != controller_channel:
                report_logger.print_error(f"FAIL: {device}: Channel mismatch. Controller={controller_channel}, {device}={channel}")
            else:
                report_logger.print_success(f"PASS: {device} operating channel matches Controller.")
            if frequency != controller_frequency:
                report_logger.print_error(f"FAIL: {device}: Frequency mismatch. Controller={controller_frequency} MHz, {device}={frequency} MHz")
            else:
                report_logger.print_success(f"PASS: {device} operating channel and frequency match Controller.")
        time.sleep(10)
        report_logger.print_title("Verify Final Channel and Frequency Information for backhaul")
        for device in extenders:
            channel = initialize.get_operating_channel(device, change_band)
            frequency = initialize.get_operating_frequency(device, change_band,backhaul_interface)
            final_channel_info[device][change_band] = {"channel": channel, "frequency": frequency}
            report_logger.print_info(f"INFO: Backhaul - {device} - {change_band} GHz: Channel={channel}, Frequency={frequency} MHz")
            if channel != controller_channel:
                report_logger.print_error(f"FAIL: {device}: Channel mismatch. Controller={controller_channel}, {device}={channel}")
            else:
                report_logger.print_success(f"PASS: {device} operating channel matches Controller.")
            if frequency != controller_frequency:
                report_logger.print_error(f"FAIL: {device}: Frequency mismatch. Controller={controller_frequency} MHz, {device}={frequency} MHz")
            else:
                report_logger.print_success(f"PASS: {device} operating channel and frequency match Controller.")
    finally:
        report_logger.print_info("INFO: Performing cleanup: Resetting Controller and rebooting all devices.")
        initialize.wifi_reset("controller", 'gui')
        time.sleep(10)
        controller_reboot_started_at = time.monotonic()
        devices = extenders + ["controller"]
        report_logger.print_info(f"INFO: Rebooting all devices: {devices}")
        for device in devices:
            time.sleep(10)
            initialize.reboot_device(device, "cli")
        time.sleep(40)
        report_logger.print_info("controller recovery initiated")
        recovery_utils.recover_device(initialize, "controller", started_at=controller_reboot_started_at, results=recovery_times, recovery_type="controller", pre_reboot_boot_id=boot_id)
        extenders_reboot_started_at = time.monotonic()
        time.sleep(60)
        for device in extenders:
            report_logger.print_info(f"{device} recovery initiated")
            recovery_utils.recover_device(initialize, device, started_at=extenders_reboot_started_at, results=recovery_times, recovery_type="agent", pre_reboot_boot_id=boot_id)
        report_logger.print_info("Cleanup completed: Controller and all Extenders have been reset and rebooted.")
        report_logger.print_test("Exiting test_multi_agent_onboarding_channel_change_during_onboarding")