# Test Case 1: EM_AP_Basic_Radio_Capability_Reporting

## Objective

Verify that the AP Capability Report sent by each Extender contains one AP Basic Radio Capabilities TLV for every radio the Extender reports in the DataElements, and that the count matches `RadioNumberOfEntries`.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | All EasyMesh Agents in the setup |
| Network Topology Type | Hybrid Topology |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. EasyMesh and IEEE 1905 services are running.
3. DataElements is accessible via rbuscli on the Controller.
4. Packet capture is available on the Controller.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Messages Validated | AP Capability Query, AP Capability Report |
| IEEE 1905 TLVs Validated | AP Basic Radio Capabilities TLV |
| DataElements | `Device.WiFi.DataElements.Network.Device.{i}.RadioNumberOfEntries` |
| Network Topology | Controller and all Extenders in an active EasyMesh Hybrid topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Get the enabled Extenders and record the AL-MAC of each. | N/A | The enabled Extenders are listed and the AL-MAC of each is recorded. |
| 2 | Read the `RadioNumberOfEntries` of the Extender from the Controller DataElements. | N/A | The radio count is obtained for each tested Extender. |
| 3 | Start IEEE 1905 packet capture (`ether proto 0x893a`). | N/A | Packet capture starts successfully before the trigger. |
| 4 | N/A | Trigger each Extender. | The trigger is applied to each tested Extender. |
| 5 | Wait until each tested Extender is back in the Network Topology. | N/A | Each tested Extender returns to the topology and an AP Capability Query is sent to it by the Controller. |
| 6 | Stop and collect the packet capture, then reassemble the captured packets. | N/A | The capture is collected and decoded successfully. |
| 7 | Find the AP Capability Query sent to each Extender and the AP Capability Report with the same MID. | Verify the Report is sent from the Extender AL-MAC to the Controller. | Each tested Extender has one AP Capability Query from the Controller and an AP Capability Report with the same MID from the Extender AL-MAC to the Controller. |
| 8 | Count the AP Basic Radio Capabilities TLVs in the matched Report of each Extender and compare with `RadioNumberOfEntries`. | N/A | The TLV count equals `RadioNumberOfEntries` for each Extender. |

---

# Test Case 2: EM_HT_Capability_Reporting_2_4GHz

## Objective

Verify that the AP Capability Report sent by each Extender that has a 2.4 GHz radio contains an HT Capabilities TLV whose RUID matches that 2.4 GHz radio.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | All EasyMesh Agents in the setup |
| Network Topology Type | Hybrid Topology |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. EasyMesh and IEEE 1905 services are running.
3. DataElements is accessible via rbuscli on the Controller.
4. Packet capture is available on the Controller.
5. At least one Extender has a 2.4 GHz radio.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Messages Validated | AP Capability Query, AP Capability Report |
| IEEE 1905 TLVs Validated | HT Capabilities TLV |
| DataElements | `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.ID` <br> `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.CurrentOperatingClassProfile.1.Class` <br> `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.CurrentOperatingClassProfile.1.Channel` <br> `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.Capabilities.HTCapabilities` |
| Radio Band | A radio is 6 GHz if its class is 131-137, otherwise 2.4 GHz if its channel is 1-14, otherwise 5 GHz if its channel is 36-177 |
| HT Capability Encoding | The decoded `HTCapabilities` is expected to be one byte that matches the HT capability byte of the IEEE 1905 HT Capabilities TLV |
| Network Topology | Controller and all Extenders in an active EasyMesh Hybrid topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Get the enabled Extenders and record the AL-MAC of each. | N/A | The enabled Extenders are listed and the AL-MAC of each is recorded. |
| 2 | Read the Radio ID and `HTCapabilities` of the Extender 2.4 GHz radio from the Controller DataElements. | N/A | The Radio ID and a non-empty `HTCapabilities` are obtained for each tested Extender. |
| 3 | Start IEEE 1905 packet capture (`ether proto 0x893a`). | N/A | Packet capture starts successfully before the trigger. |
| 4 | N/A | Trigger each Extender. | The trigger is applied to each tested Extender. |
| 5 | Wait until each tested Extender is back in the Network Topology. | N/A | Each tested Extender returns to the topology and an AP Capability Query is sent to it by the Controller. |
| 6 | Stop and collect the packet capture, then reassemble the captured packets. | N/A | The capture is collected and decoded successfully. |
| 7 | Find the AP Capability Query sent to each Extender and the AP Capability Report with the same MID. | Verify the Report is sent from the Extender AL-MAC to the Controller. | Each tested Extender has one AP Capability Query from the Controller and an AP Capability Report with the same MID from the Extender AL-MAC to the Controller. |
| 8 | Find the HT Capabilities TLV in the matched Report whose RUID matches the Radio ID of the 2.4 GHz radio. | N/A | An HT Capabilities TLV with the RUID equal to the Radio ID of the 2.4 GHz radio is present. HT Capabilities TLVs of other radios are not used. |
| 9 | Compare the HT capability byte in the TLV with the decoded `HTCapabilities` of that radio. | N/A | The TLV byte equals the `HTCapabilities` of the same radio. |

---

# Test Case 3: EM_HT_Capability_Reporting_5GHz

## Objective

Verify that the AP Capability Report sent by each Extender that has a 5 GHz radio contains an HT Capabilities TLV whose RUID matches that 5 GHz radio. The Report must be correlated to its Query by the same MID.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | All EasyMesh Agents in the setup |
| Network Topology Type | Hybrid Topology |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. EasyMesh and IEEE 1905 services are running.
3. DataElements is accessible via rbuscli on the Controller.
4. Packet capture is available on the Controller.
5. At least one Extender has a 5 GHz radio.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Messages Validated | AP Capability Query, AP Capability Report |
| IEEE 1905 TLVs Validated | HT Capabilities TLV |
| DataElements | `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.ID` <br> `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.CurrentOperatingClassProfile.1.Class` <br> `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.CurrentOperatingClassProfile.1.Channel` <br> `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.Capabilities.HTCapabilities` |
| Radio Band | A radio is 6 GHz if its class is 131-137, otherwise 2.4 GHz if its channel is 1-14, otherwise 5 GHz if its channel is 36-177 |
| HT Capability Encoding | The decoded `HTCapabilities` is expected to be one byte that matches the HT capability byte of the IEEE 1905 HT Capabilities TLV |
| Network Topology | Controller and all Extenders in an active EasyMesh Hybrid topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Get the enabled Extenders and record the AL-MAC of each. | N/A | The enabled Extenders are listed and the AL-MAC of each is recorded. |
| 2 | Read the Radio ID and `HTCapabilities` of each Extender 5 GHz radio from the Controller DataElements. | N/A | The Radio ID and a non-empty `HTCapabilities` are obtained for each 5 GHz radio of each tested Extender. |
| 3 | Start IEEE 1905 packet capture (`ether proto 0x893a`). | N/A | Packet capture starts successfully before the trigger. |
| 4 | N/A | Trigger each Extender. | The trigger is applied to each tested Extender. |
| 5 | Wait until each tested Extender is back in the Network Topology. | N/A | Each tested Extender returns to the topology and an AP Capability Query is sent to it by the Controller. |
| 6 | Stop and collect the packet capture, then reassemble the captured packets. | N/A | The capture is collected and decoded successfully. |
| 7 | Find the AP Capability Query sent to each Extender and the AP Capability Report with the same MID. | Verify the Report is sent from the Extender AL-MAC to the Controller. | Each tested Extender has one AP Capability Query from the Controller and an AP Capability Report with the same MID from the Extender AL-MAC to the Controller. |
| 8 | For each 5 GHz radio, find the HT Capabilities TLV in the matched Report whose RUID matches the Radio ID of that radio. | N/A | An HT Capabilities TLV with the RUID equal to the Radio ID of the 5 GHz radio is present. HT Capabilities TLVs of other radios are not used. |
| 9 | Compare the HT capability byte in the TLV with the decoded `HTCapabilities` of that radio. | N/A | The TLV byte equals the `HTCapabilities` of the same radio. |

---

# Test Case 4: EM_VHT_Capability_Reporting_5GHz

## Objective

Verify that the AP Capability Report sent by each Extender contains one VHT Capabilities TLV for every VHT capable 5 GHz radio, with the RUID matching that radio. The Report must be correlated to its Query by the same MID.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | All EasyMesh Agents in the setup |
| Network Topology Type | Hybrid Topology |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. EasyMesh and IEEE 1905 services are running.
3. DataElements is accessible via rbuscli on the Controller.
4. Packet capture is available on the Controller.
5. At least one Extender has a VHT capable 5 GHz radio.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Messages Validated | AP Capability Query, AP Capability Report |
| IEEE 1905 TLVs Validated | VHT Capabilities TLV |
| DataElements | `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.ID` <br> `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.CurrentOperatingClassProfile.1.Class` <br> `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.CurrentOperatingClassProfile.1.Channel` <br> `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.Capabilities.VHTCapabilities` |
| Radio Band | A radio is 6 GHz if its class is 131-137, otherwise 2.4 GHz if its channel is 1-14, otherwise 5 GHz if its channel is 36-177 |
| VHT Capable Radio | A 5 GHz radio that supports VHT |
| Network Topology | Controller and all Extenders in an active EasyMesh Hybrid topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Get the enabled Extenders and record the AL-MAC of each. | N/A | The enabled Extenders are listed and the AL-MAC of each is recorded. |
| 2 | Read the Radio ID and `VHTCapabilities` of each Extender 5 GHz radio from the Controller DataElements and select the VHT capable radios. | N/A | The Radio ID and `VHTCapabilities` are obtained for each VHT capable 5 GHz radio of each tested Extender. |
| 3 | Start IEEE 1905 packet capture (`ether proto 0x893a`). | N/A | Packet capture starts successfully before the trigger. |
| 4 | N/A | Trigger each Extender. | The trigger is applied to each tested Extender. |
| 5 | Wait until each tested Extender is back in the Network Topology. | N/A | Each tested Extender returns to the topology and an AP Capability Query is sent to it by the Controller. |
| 6 | Stop and collect the packet capture, then reassemble the captured packets. | N/A | The capture is collected and decoded successfully. |
| 7 | Find the AP Capability Query sent to each Extender and the AP Capability Report with the same MID. | Verify the Report is sent from the Extender AL-MAC to the Controller. | Each tested Extender has one AP Capability Query from the Controller and an AP Capability Report with the same MID from the Extender AL-MAC to the Controller. |
| 8 | For each VHT capable 5 GHz radio, find the VHT Capabilities TLV in the matched Report whose RUID matches the Radio ID of that radio. | N/A | One VHT Capabilities TLV with the RUID equal to the Radio ID is present for each VHT capable 5 GHz radio, and every such radio is validated. VHT Capabilities TLVs of other radios are not used. |
| 9 | For each VHT capable 5 GHz radio, compare the VHT capability bytes in the TLV with the decoded `VHTCapabilities` of that radio. | N/A | The TLV bytes equal the `VHTCapabilities` of the same radio for every VHT capable 5 GHz radio. |

---

# Test Case 5: EM_Backhaul_STA_Capability_Reporting

## Objective

Verify that each Extender with an active Wi-Fi backhaul answers a Backhaul STA Capability Query with a Backhaul STA Capability Report that has the same MID and reports a radio ID that belongs to that Extender.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | All EasyMesh Agents in the setup |
| Network Topology Type | Hybrid Topology |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. EasyMesh and IEEE 1905 services are running.
3. DataElements is accessible via rbuscli on the Controller.
4. Packet capture is available on the Controller.
5. At least one Extender has an active Wi-Fi backhaul connection.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Messages Validated | Backhaul STA Capability Query, Backhaul STA Capability Report |
| Fields Verified | Extender AL-MAC, radio ID (RUID) in the Report, which must be one of the Extender radio IDs |
| Validation Scope | The Report radio ID is checked to be one of the Extender radio IDs. It is not checked to be the active backhaul STA radio, because the DataElements on the tested platform do not expose the backhaul STA radio |
| Network Topology | Controller and all Extenders in an active EasyMesh Hybrid topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Get the enabled Extenders and record the AL-MAC of each. | N/A | The enabled Extenders are listed and the AL-MAC of each is recorded. |
| 2 | N/A | Verify the Wi-Fi backhaul of each Extender is connected and the Controller AL MAC is learned on the wireless backhaul port. | Each tested Extender has an active Wi-Fi backhaul and learns the Controller AL MAC on the wireless backhaul port. |
| 3 | Read all the radio IDs of the Extender from the Controller DataElements. | N/A | The radio IDs of each tested Extender are obtained. |
| 4 | Start IEEE 1905 packet capture (`ether proto 0x893a`). | N/A | Packet capture starts successfully before the trigger. |
| 5 | N/A | Trigger each Extender. | The trigger is applied to each tested Extender. |
| 6 | Wait until each tested Extender is back in the Network Topology. | N/A | Each tested Extender returns to the topology and a Backhaul STA Capability Query is sent to it by the Controller. |
| 7 | Stop and collect the packet capture, then reassemble the captured packets. | N/A | The capture is collected and decoded successfully. |
| 8 | Find the Backhaul STA Capability Query sent to each Extender and the Backhaul STA Capability Report with the same MID. | Verify the Report is sent from the Extender AL-MAC to the Controller. | Each tested Extender has one Query from the Controller and a Report with the same MID from the Extender AL-MAC to the Controller. |
| 9 | Verify the radio ID in the matched Report against the recorded radio IDs of the same Extender. | N/A | The reported radio ID is one of the radio IDs of the same Extender. |

---
