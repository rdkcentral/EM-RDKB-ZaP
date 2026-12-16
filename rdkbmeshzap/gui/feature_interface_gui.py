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
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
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

    def set_channel_preference_for_band(self, device: str, band: str, uncheck_channel: int, check_channel: int, priority: int):
        """
        Set and apply a radio-band channel preference.
        """
        zi_logger.print_context()
        self._create_ui_obj(device)
        self.ui_obj.ui_navigate_to_home_page(device)
        time.sleep(3)
        self.ui_obj.ui_navigate_to_required_page("Wireless Settings")
        time.sleep(3)
        self.apply_channel_preference(band, uncheck_channel, check_channel, priority)
        time.sleep(3)

    def get_available_channels_for_band(self, device: str, band: str) -> list[int]:
        """
        Get enabled channel options for a radio band.
        """
        zi_logger.print_context()
        self._create_ui_obj(device)
        self.ui_obj.ui_navigate_to_home_page(device)
        time.sleep(3)
        self.ui_obj.ui_navigate_to_required_page("Wireless Settings")
        time.sleep(3)
        return self.ui_get_available_channels(band)

    def click_visible_control(self, control):
        """Click the first visible and enabled control."""
        page = self.ui_obj._page
        for index in range(control.count()):
            candidate = control.nth(index)
            if candidate.is_visible() and candidate.is_enabled():
                candidate.click()
                page.wait_for_timeout(500)
                return True
        return False

    def find_visible_channel_row(self, channel):
        """Find the visible row for a channel."""
        rows = self.ui_obj._page.locator(f"div.list-row[data-channel=\"{channel}\"]")
        for index in range(rows.count()):
            row = rows.nth(index)
            if row.is_visible():
                return row
        return None

    def ui_get_available_channels(self, band: str) -> list[int]:
        """Get enabled channels for the selected radio band."""
        if band != "2.4":
            self.select_channel_band(band)
        rows = self.ui_obj._page.locator("div.list-row[data-channel]")
        channels = set()
        for index in range(rows.count()):
            row = rows.nth(index)
            if not row.is_visible():
                continue
            checkbox = row.locator("input.ch-check").first
            if checkbox.count() == 0:
                raise RuntimeError("Visible channel row does not contain a channel checkbox")
            if not checkbox.is_enabled():
                continue
            channel_value = row.get_attribute("data-channel")
            try:
                channels.add(int(channel_value))
            except (TypeError, ValueError) as error:
                raise ValueError(f"Invalid channel value in UI: {channel_value!r}") from error
        return sorted(channels)

    def select_channel_band(self, band: str):
        """Select a radio band in Wireless Settings."""
        band_labels = {
            "2.4": ("2.4 GHz", "2.4G", "2G"),
            "5": ("5 GHz", "5G"),
            "6": ("6 GHz", "6G"),
        }
        if band not in band_labels:
            raise ValueError(f"Unsupported channel band: {band}")
        page = self.ui_obj._page
        for value in (band, *band_labels[band]):
            selectors = (
                f"[data-band=\"{value}\"]",
                f"[data-radio-band=\"{value}\"]",
                f"[data-frequency-band=\"{value}\"]",
            )
            for selector in selectors:
                if self.click_visible_control(page.locator(selector)):
                    return
        for label in band_labels[band]:
            control = page.get_by_role("tab", name=label, exact=False)
            if self.click_visible_control(control):
                return
        for label in band_labels[band]:
            selectors = (
                f"button:has-text('{label}')",
                f"a:has-text('{label}')",
                f"label:has-text('{label}')",
                f"[role='button']:has-text('{label}')",
                f"li:has-text('{label}')",
            )
            for selector in selectors:
                if self.click_visible_control(page.locator(selector)):
                    return
        raise Exception(f"Unable to select {band} GHz radio band in Wireless Settings")

    def apply_channel_preference(self, band: str, uncheck_channel: int, check_channel: int, priority: int):
        """Select a channel and apply its preference."""
        zi_logger.print_context()
        page = self.ui_obj._page
        try:
            if band != "2.4":
                self.select_channel_band(band)
            uncheck_row = self.find_visible_channel_row(uncheck_channel)
            if uncheck_row is not None:
                uncheck_checkbox = uncheck_row.locator("input.ch-check").first
                if uncheck_checkbox.is_checked():
                    uncheck_checkbox.evaluate("(element) => element.click()")
            check_row = self.find_visible_channel_row(check_channel)
            if check_row is None:
                raise Exception(f"Channel row not visible for channel: {check_channel}")
            check_checkbox = check_row.locator("input.ch-check").first
            if not check_checkbox.is_checked():
                check_checkbox.evaluate("(element) => element.click()")
            pref_select = check_row.locator("select.pref-inline-dd").first
            pref_btn = check_row.locator("button.pref-choose").first
            if pref_btn.count() > 0 and pref_btn.is_enabled():
                pref_btn.click()
            if pref_select.count() > 0:
                pref_select.evaluate("el => el.removeAttribute('hidden')")
                pref_select.select_option(str(priority))
            if page.locator("#save-radio-settings").count() > 0:
                try:
                    page.wait_for_selector("#save-radio-settings:not([disabled])", timeout=5000)
                except Exception:
                    pass
                page.locator("#save-radio-settings").click()
        except PlaywrightTimeoutError as error:
            raise Exception(f"Timeout occurred while setting channel preference: {error}")
        except Exception as error:
            zi_logger.log(f"Failed to set channel preference: {error}")
            raise Exception(f"ERROR : {error}")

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

    def set_radio_state(self, device: str, band: str, enable: bool) -> bool:
        """
        Set the radio state for a band in Wireless Settings.
        """
        zi_logger.print_context()
        self._create_ui_obj(device)
        self.ui_obj.ui_navigate_to_home_page(device)
        time.sleep(3)
        self.ui_obj.ui_navigate_to_required_page("Wireless Settings")
        time.sleep(3)
        return self.ui_set_radio_state(band, enable)

    def ui_set_radio_state(self, band: str, enable: bool) -> bool:
        """Set, apply, and verify a Fronthaul radio setting."""
        band_controls = {
            "2g": ("#band-24", "2.4 GHz"),
            "5g": ("#band-5", "5 GHz"),
            "6g": ("#band-6", "6 GHz"),
        }
        control = band_controls.get(band)
        if control is None:
            zi_logger.log(f"FAIL: Unsupported radio band: {band}")
            return False
        checkbox_selector, band_name = control
        page = self.ui_obj._page
        if not page:
            zi_logger.log("FAIL: UI page not initialized")
            return False
        edit_button = page.locator("button[onclick*=\"editProfile('Fronthaul')\"]")
        if edit_button.count() != 1:
            zi_logger.log("FAIL: Could not uniquely locate the Fronthaul profile Edit button")
            return False
        edit_dialog_open = True
        try:
            edit_button.click()
            checkbox = page.locator(checkbox_selector)
            if checkbox.count() != 1:
                zi_logger.log(f"FAIL: Could not uniquely locate the {band_name} radio checkbox")
                return False
            desired_state = bool(enable)
            current_state = checkbox.is_checked()
            if current_state == desired_state:
                checkbox.set_checked(not desired_state)
            if checkbox.is_checked() != desired_state:
                checkbox.set_checked(desired_state)
            if checkbox.is_checked() != desired_state:
                zi_logger.log(f"FAIL: {band_name} radio checkbox did not change to {desired_state}")
                return False
            save_button = page.get_by_role("button", name="Save Profile", exact=True)
            if save_button.count() != 1:
                zi_logger.log("FAIL: Could not uniquely locate the radio settings Save button")
                return False
            save_button.click()
            page.wait_for_selector("#save-profile-settings:not([disabled])", timeout=15000)
            apply_button = page.locator("#save-profile-settings")
            if apply_button.count() != 1:
                zi_logger.log("FAIL: Could not uniquely locate the Apply Network profile button")
                return False
            apply_button.click()
            edit_dialog_open = False
            edit_button.click()
            edit_dialog_open = True
            saved_checkbox = page.locator(checkbox_selector)
            if saved_checkbox.count() != 1:
                zi_logger.log(f"FAIL: Could not verify the saved {band_name} radio setting")
                return False
            if saved_checkbox.is_checked() != desired_state:
                zi_logger.log(f"FAIL: Saved {band_name} radio setting did not persist as {desired_state}")
                return False
            self.ui_obj.ui_close_profile_dialog(checkbox_selector)
            edit_dialog_open = False
        except PlaywrightTimeoutError as error:
            zi_logger.log(f"FAIL: Timed out updating the radio settings: {error}")
            return False
        finally:
            if edit_dialog_open:
                try:
                    self.ui_obj.ui_close_profile_dialog(checkbox_selector)
                except Exception as error:
                    zi_logger.log(f"FAIL: Could not close the Fronthaul profile dialog: {error}")
        return True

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
        self.ui_obj.ui_update_input_and_save("Fronthaul", "#profile-passphrase", password)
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