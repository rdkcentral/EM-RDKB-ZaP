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

from zaero.bridge.database_module import DatabaseModule
from zaero.bridge.connection_modules import ConnectionModules
from zaero.bridge.ui_modules import UiModules
import zaero.utils.zi_logger as zi_logger
import time

class FeatureInterfaceGUI(DatabaseModule,
                          ConnectionModules,
                          UiModules):
    
    def __init__(self):
        zi_logger.print_context()
        ConnectionModules.__init__(self)
        DatabaseModule.__init__(self)
        UiModules.__init__(self)
        self.db_obj = self.get_database_module_object()
        zi_logger.log(f"==== db_obj : {self.db_obj}")

    def _create_ui_obj(self, device):
        zi_logger.print_context()
        platform = self.db_obj.read_from_database(device, 'platform')
        self.ui_obj = self.get_ui_module_object(platform)

    def set_ssid(self,
                device: str,
                index: str,
                ssid: str):
        """
        To set SSID in the GUI Application
        """
        zi_logger.print_context()
        self._create_ui_obj(device)
        self.ui_obj.ui_navigate_to_home_page(device)
        time.sleep(3)
        self.ui_obj.ui_navigate_to_required_page( "Wireless Settings")
        time.sleep(3)
        self.ui_obj.ui_update_input_and_save("Fronthaul", "#profile-ssid", ssid)        
        time.sleep(3)

    def get_ssid(self,
                 device: str,
                 index: str) -> str:
        """
        To get SSID in the GUI Application
        """
        zi_logger.print_context()
        raise NotImplementedError("FeatureInterfaceGUI.get_ssid() is not implemented")

    def check_ssid(self,
                   device: str,
                   index: str,
                   ssid: str) -> None:        
        """
        To read ssid from mariadb in controller
        """
        zi_logger.print_context()
        raise NotImplementedError("FeatureInterfaceGUI.check_ssid() is not implemented")

    def wifi_reset(self,
                 device: str):
        """
        To reset WiFi in the GUI Application
        """
        zi_logger.print_context()
        self._create_ui_obj(device)
        self.ui_obj.ui_navigate_to_home_page(device)
        time.sleep(3)
        self.ui_obj.ui_navigate_to_required_page( "System Settings")
        time.sleep(3)
        self.ui_obj.ui_set_dialog_handler()
        time.sleep(3)
        self.ui_obj.ui_click_button("#reset-btn")        
        time.sleep(3)

    def set_ap_metrics_reporting_interval(self, device: str, interval: int, apply_scope: str = "all"):
        """
        To set the AP Metrics reporting interval from Policy Settings.
        """
        zi_logger.print_context()
        self._create_ui_obj(device)
        self.ui_obj.ui_navigate_to_home_page(device)
        time.sleep(3)
        self.ui_obj.ui_navigate_to_required_page("Policy Settings")
        time.sleep(3)
        self.ui_obj.ui_set_dialog_handler()
        try:
            page = self.ui_obj._page
            page.locator(
                f"input[name='applyScope-ap'][value='{apply_scope}']"
            ).check()
            page.fill("#ap-interval", str(interval))
            page.locator(
                "button.apply-section[data-section='ap-metrics']"
            ).click()
            page.wait_for_timeout(3000)
            page.locator("#apply-policy-settings").click()
            page.wait_for_timeout(5000)
        except Exception as error:
            zi_logger.log("Failed to set AP Metrics reporting interval")
            raise RuntimeError(
                f"Could not set AP Metrics reporting interval: {error}"
            ) from error

    def get_ap_metrics_reporting_interval(self, device: str) -> str:
        """
        To read the AP Metrics reporting interval from Policy Settings.
        """
        zi_logger.print_context()
        self._create_ui_obj(device)
        self.ui_obj.ui_navigate_to_home_page(device)
        time.sleep(3)
        self.ui_obj.ui_navigate_to_required_page("Policy Settings")
        time.sleep(3)
        try:
            return self.ui_obj._page.locator("#ap-interval").input_value()
        except Exception as error:
            zi_logger.log("Failed to read AP Metrics reporting interval")
            raise RuntimeError(
                f"Could not read AP Metrics reporting interval: {error}"
            ) from error

    def set_channel_preference_for_band(
            self,
            device: str,
            band: str,
            uncheck_channel: int,
            check_channel: int,
            priority: int):
        """
        Set the channel preference for a radio band on the device via the GUI.
        """
        zi_logger.print_context()
        self._create_ui_obj(device)
        self.ui_obj.ui_navigate_to_home_page(device)
        time.sleep(3)
        self.ui_obj.ui_navigate_to_required_page("Wireless Settings")
        time.sleep(3)
        self.ui_obj.apply_channel_preference(
            band, uncheck_channel, check_channel, priority)
        time.sleep(3)

    def set_channel_preference_for_2_4_band(self, device: str, uncheck_channel: int, check_channel: int, priority: int):
        """Set the channel preference for the 2.4 GHz band via the GUI."""
        return self.set_channel_preference_for_band(
            device, "2.4", uncheck_channel, check_channel, priority)

    def set_channel_preference_for_5g_band(self, device: str, uncheck_channel: int, check_channel: int, priority: int):
        """Set the channel preference for the 5 GHz band via the GUI."""
        return self.set_channel_preference_for_band(
            device, "5", uncheck_channel, check_channel, priority)

    def set_channel_preference_for_6g_band(self, device: str, uncheck_channel: int, check_channel: int, priority: int):
        """Set the channel preference for the 6 GHz band via the GUI."""
        return self.set_channel_preference_for_band(
            device, "6", uncheck_channel, check_channel, priority)

    def set_fronthaul_network_state(self,
                                    device: str,
                                    profile: str,
                                    enable: bool):
        """
        To toggle network profile in the GUI Application
        """
        zi_logger.print_context()
        self._create_ui_obj(device)
        self.ui_obj.ui_navigate_to_home_page(device)
        time.sleep(3)
        self.ui_obj.ui_navigate_to_required_page("Wireless Settings")
        time.sleep(3)
        result = self.ui_obj.set_fronthaul_network_state(profile, enable)
        time.sleep(3)
        return result

    def set_2g_radio_state(self, device: str, enable: bool) -> bool:
        """
        To set the 2.4 GHz radio state in the GUI Application
        """
        return self.set_radio_state(device, "2g", enable)

    def set_5g_radio_state(self, device: str, enable: bool) -> bool:
        """
        To set the 5 GHz radio state in the GUI Application
        """
        return self.set_radio_state(device, "5g", enable)

    def set_6g_radio_state(self, device: str, enable: bool) -> bool:
        """
        To set the 6 GHz radio state in the GUI Application
        """
        return self.set_radio_state(device, "6g", enable)

    def set_radio_state(self, device: str, band: str, enable: bool) -> bool:
        """
        To set the radio state for the specified band in the GUI Application
        """
        zi_logger.print_context()
        self._create_ui_obj(device)
        self.ui_obj.ui_navigate_to_home_page(device)
        time.sleep(3)
        self.ui_obj.ui_navigate_to_required_page("Wireless Settings")
        time.sleep(3)
        return self.ui_obj.ui_set_radio_state(band, enable)

    def get_fronthaul_password(self,
            device: str) -> str:
        """
        To get fronthaul password in the GUI Application
        """
        zi_logger.print_context()
        self._create_ui_obj(device)
        self.ui_obj.ui_navigate_to_home_page(device)
        time.sleep(3)
        self.ui_obj.ui_navigate_to_required_page( "Wireless Settings")
        time.sleep(3)
        return self.ui_obj.ui_get_input_value("Fronthaul", "#profile-passphrase")

    def set_fronthaul_password(self, device: str, password: str) -> None:
        """
        Set the fronthaul password in the GUI Application.
        """
        zi_logger.print_context()
        self._create_ui_obj(device)
        self.ui_obj.ui_navigate_to_home_page(device)
        time.sleep(3)
        self.ui_obj.ui_navigate_to_required_page("Wireless Settings")
        time.sleep(3)
        self.ui_obj.ui_update_input_and_save(
            "Fronthaul", "#profile-passphrase", password
        )
        time.sleep(3)

    def get_security_mode(self,device: str) -> str:
        """
        To get the security mode of the fronthaul network
        """
        zi_logger.print_context()
        self._create_ui_obj(device)
        self.ui_obj.ui_navigate_to_home_page(device)
        time.sleep(3)
        self.ui_obj.ui_navigate_to_required_page("Wireless Settings")
        time.sleep(3)        
        try:
            page = self.ui_obj._page
            security_text = page.locator(".profile-card:has(h4:text('Home Network')) .profile-detail:has(.label:text('Security')) .value").inner_text()
            security_mode = security_text.strip().replace('🔒', '').replace('\n', ' ').strip()
            return security_mode
        except Exception as error:
            raise RuntimeError(f"Could not get security mode: {error}") from error

    def get_supported_security_modes(self, device: str) -> list:
        """
        Get all supported security modes for the Home Network profile
        """
        zi_logger.print_context()
        self._create_ui_obj(device)
        self.ui_obj.ui_navigate_to_home_page(device)
        time.sleep(3)
        self.ui_obj.ui_navigate_to_required_page("Wireless Settings")
        time.sleep(3)
        
        try:
            page = self.ui_obj._page
            # Click Edit button for Home Network profile
            edit_button = page.locator(".profile-card:has(h4:text('Home Network')) button:has-text('Edit')")
            edit_button.click()
            time.sleep(2)
            zi_logger.log("Clicked Edit button for Home Network profile")
            # Get the security mode dropdown by ID
            security_dropdown = page.locator("select#profile-security")
            # Get all options from the dropdown
            options = security_dropdown.locator("option").all()
            supported_modes = []
            for option in options:
                mode_text = option.inner_text().strip()
                if mode_text and mode_text.lower() != "select an option":
                    supported_modes.append(mode_text)
            # Close the edit dialog by pressing Escape
            page.keyboard.press('Escape')
            time.sleep(1)
            return supported_modes
        except Exception as error:
            zi_logger.log(f"Failed to get supported security modes: {error}")
            raise RuntimeError(f"Could not get supported security modes: {error}") from error

    def set_security_mode(self, device: str, security_mode: str):
        """
        Set the security mode for the Home Network profile.
        """
        zi_logger.print_context()
        self._create_ui_obj(device)
        self.ui_obj.ui_navigate_to_home_page(device)
        time.sleep(3)
        self.ui_obj.ui_navigate_to_required_page("Wireless Settings")
        time.sleep(3)
        try:
            page = self.ui_obj._page
            # Click Edit button for Home Network profile
            edit_button = page.locator(".profile-card:has(h4:text('Home Network')) button:has-text('Edit')")
            edit_button.click()
            time.sleep(2)
            # Set the security mode dropdown by ID
            security_dropdown = page.locator("select#profile-security")
            time.sleep(2)
            security_dropdown.select_option(label=security_mode)
            # zi_logger.log(f"Set security mode to: {security_mode}")
            time.sleep(2)
            page.click("button[type='submit']")
            time.sleep(2)
            page.wait_for_selector("#save-profile-settings:not([disabled])")
            time.sleep(2)
            page.click("#save-profile-settings")
            # Save button lives in the edit dialog, not inside the profile card          
        except Exception as error:
            zi_logger.log(f"Failed to set security mode: {error}")
            raise RuntimeError(f"Could not set security mode: {error}") from error