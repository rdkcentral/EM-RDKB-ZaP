# Multi-Agent Onboarding
---

## Test Case 1: EM_MultiAgentOnboarding_Sequential3Agents

## Objective

Verify that 3 EasyMesh Agents can successfully complete Multi-Agent onboarding  when onboarded one at a time, in sequence, and that the Controller's Data Elements model reflects each Agent immediately after it joins.

---

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Agent 1–3 | EasyMesh Agents (onboarded one at a time) |

---

## Pre-Requisites

1. Controller is powered up and in a clean/reset state .
2. All 3 Agents are factory-reset (unconfigured / no prior credentials).

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Number of Agents | 3 |	
| Onboarding order | Agent 1 → Agent 2 → Agent 3 |
| Onboarding method | AP-Autoconfiguration Search/Response + WSC M1/M2 |
| Wait between onboardings | Sufficient time for one Agent to fully complete before starting the next |
| Query object (count) | `Device.WiFi.DataElements.Network.DeviceNumberOfEntries` |

---

## Test Procedure and Expected Results

| Step Number | Controller | Agent | Expected Result |
|-------------|-----------|-------|-----------------|
| 1 | Get enabled extenders | N/A | Returns List of extenders enabled for initial topology device count |
| 2 | Query `rbuscli get Device.WiFi.DataElements.Network.DeviceNumberOfEntries`. | All Agents held in factory-reset/unconfigured state. | Returns 1 (Controller only). |
| 3 | N/A| Power off all enabled extenders using PDU| All extenders should be inactive state |
| 4 | N/A |Turn on Extender1. | Agent 1 completes onboarding |
| 5 | Query `rbuscli get Device.WiFi.DataElements.Network.DeviceNumberOfEntries` . | N/A | `DeviceNumberOfEntries` = 2 (Controller + Agent 1) |
| 6 | Repeat Steps 4–5 for Agent 2 (only after Agent 1 onboarding fully completes). | Power on Agent 2. | `DeviceNumberOfEntries` = 3. |
| 7 | Repeat Steps 4–5 for Agent 3. | Power on Agent 3. | `DeviceNumberOfEntries` = 4. |
| 8 | Validate mesh ap configurations | N/A | Returns whether all services and configurations are enabled. |

---

# Test Case 2: EM_MultiAgentOnboarding_Parallel_Agents

## Objective

Verify that 3 EasyMesh Agents can successfully complete Multi-AP onboarding to a single Controller when powered on and onboarded simultaneously (parallel/near-concurrent CMDU exchanges).

---

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Agent 1–3 | EasyMesh Agents (powered on together) |

---

## Pre-Requisites

1. Controller is powered up and in a clean/reset state (0 onboarded Agents).
2. All 3 Agents are factory-reset (unconfigured).
3. All Agents connected to the same shared backhaul medium as the Controller.
4. Packet capture tool available on Controller/backhaul to observe concurrent CMDU exchanges.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Number of Agents | 3 |
| Onboarding trigger | All 3 Agents powered on within the same short window |
| Onboarding method | AP-Autoconfiguration Search/Response + WSC M1/M2 |
| Query object (count) | `Device.WiFi.DataElements.Network.DeviceNumberOfEntries` |
| Query object (per-device ID) | `Device.WiFi.DataElements.Network.Device.{i}.ID` |

---

## Test Procedure and Expected Results

| Step Number | Controller | Agent | Expected Result |
|-------------|-----------|-------|-----------------|
| 1 | Get enabled extenders | N/A | Returns List of extenders enabled for initial topology device count |
| 2 | Query `rbuscli get Device.WiFi.DataElements.Network.DeviceNumberOfEntries`. | N/A | Returns the number of ap (controller + enabled extenders) in network. |
| 3 | N/A| Power off all enabled extenders using PDU| All extenders should be inactive state |
| 4 | N/A |Turn on all the Extenders. | Agent 1-3 completes onboarding |
| 5 | Query `rbuscli get Device.WiFi.DataElements.Network.DeviceNumberOfEntries` . | N/A | `DeviceNumberOfEntries` = 4 (Controller + 3 Agents) |
| 6 | Validate mesh ap configurations like  `mld0 vap configuration`,`mesh and ioT vap configurations`.`mld links to private vaps`,`mesh backhaul interfaces`,`extender parent connections` and `mesh service status` | N/A | Returns whether all services and configurations are enabled. |

---

# Test Case 3: EM_MultiAgentOnboarding_TopologyDeviceCount

## Objective

Verify that after onboarding, the Controller's topology data model reflects exactly 3 onboarded Agents (plus the Controller itself), with each Agent represented by a distinct Device entry.

---

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Agent 1–3 | EasyMesh Agents (already onboarded) |

---

## Pre-Requisites

1. All 3 Agents have completed onboarding to the Controller .
2. rbuscli is available on the Controller.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Expected total Device entries | 4 (1 Controller + 3 Agents) |
| Query object (count) | `Device.WiFi.DataElements.Network.DeviceNumberOfEntries` |
| Query object (per-entry ID) | `Device.WiFi.DataElements.Network.Device.{i}.ID` |
| Query object (per-entry radio count) | `Device.WiFi.DataElements.Network.Device.{i}.RadioNumberOfEntries` |

---

## Test Procedure and Expected Results

| Step Number | Controller | Agent | Expected Result |
|-------------|-----------|-------|-----------------|
| 1 | Query `rbuscli get Device.WiFi.DataElements.Network.DeviceNumberOfEntries`. | N/A | Returns 4. |
| 2 | Retrieve and store device index into database for controller and agents | N/A | Returns index value |
| 3 | Query `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.ID` for i = 1 through 3. | N/A | Returns 4 distinct AL MAC addresses (1 Controller + 3 Agents). |
| 4 | Cross-reference each returned AL MAC address against the known MAC address of each physical Controller/Agent. | N/A | Every entry maps 1:1 to a known device; no unknown or unmapped entries. |
| 5 | Query `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.RadioNumberOfEntries` for each of the 3 Agent entries. | N/A | Each Agent entry reports a non-zero Radio count matching that Agent's actual radio configuration. |
| 6 | Confirm no entry count drift by re-querying `DeviceNumberOfEntries` after a short idle period. | N/A | Count remains 4 (stable, not fluctuating). |

---

# Test Case 4: EM_MultiAgentOnboarding_NoDuplicateEntries

## Objective

Verify that no duplicate Agent entries are created in the Controller's topology after all 3 Agents complete onboarding.

---

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Agent 1–3 | EasyMesh Agents (already onboarded) |

---

## Pre-Requisites

1. All 3 Agents have completed onboarding to the Controller.
2. rbuscli available on the Controller.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Expected unique AL MAC entries | 3 (Agents only, excluding Controller) |
| Query object | `Device.WiFi.DataElements.Network.Device.{i}.ID` |
| Cross-check object | `Device.WiFi.DataElements.Network.DeviceNumberOfEntries` |

---

## Test Procedure and Expected Results

| Step Number | Controller | Agent | Expected Result |
|-------------|-----------|-------|-----------------|
| 1 | Retrieve and store device index into database for controller and agents | N/A | Returns index value |
| 2 | Query `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.ID` for all entries. | N/A | Returns 4 entries total (1 Controller + 3 Agents). |
| 3 | Extract the AL MAC address value from each entry and compare against the full list for exact-match duplicates. | N/A | All 4 AL MAC addresses are unique; no two entries share the same MAC address. |
| 4 | Cross-check the count of unique AL MAC addresses against `rbuscli get Device.WiFi.DataElements.Network.DeviceNumberOfEntries`. | N/A | Unique count equals `DeviceNumberOfEntries` ; no discrepancy indicating a hidden duplicate. |
| 5 | Requery Device id `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.ID` after rebooting Extender | Reboot Extender 1 | No duplicate entries - returns 4 entries |
| 6 | Requery Device Number of Entries `rbuscli get Device.WiFi.DataElements.Network.DeviceNumberOfEntries` and compare with initial count | N/A | Count should be 4. |

---

# Test Case 5: EM_MultiAgentOnboarding_StaggeredJoin

## Objective

Verify that when 2 Agents are already onboarded and a 3rd Agent joins mid-sequence (staggered onboarding), the Controller correctly onboards the new Agent without disrupting the existing 2 Agents' topology state.

---

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Agent 1–2 | EasyMesh Agents (already onboarded, active) |
| Agent 3 | EasyMesh Agent (joins after Agents 1–2 are stable) |

---

## Pre-Requisites

1. Agents 1–2 are onboarded and topology is stable (verified via `DeviceNumberOfEntries` = 3).
2. Agent 3 is factory-reset (unconfigured)

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Pre-existing onboarded Agents | 2 (Agent 1–2) |
| Joining Agent | Agent 3 |
| Trigger | Power on / factory-reset-and-join Agent 3 while Agents 1–2 remain active |
| Query object (count) | `Device.WiFi.DataElements.Network.DeviceNumberOfEntries` |
| Query object (baseline stability) | `Device.WiFi.DataElements.Network.Device.{i}.ID` |

---

## Test Procedure and Expected Results

| Step Number | Controller | Agent | Expected Result |
|-------------|-----------|-------|-----------------|
| 1 | Get enabled extenders | N/A | Returns List of extenders enabled for initial topology device count |
| 2 | Retriving and storing device index in database| N/A | Stores all the indexes in database |
| 3 | Query`Device.{i}.ID` for Agents 1–3 as baseline. | Agents 1–3 remain powered on and active. | Returns device id for enabled extenders and controller |
| 4 | Query `rbuscli get Device.WiFi.DataElements.Network.DeviceNumberOfEntries`. | N/A | Returns 4 (Controller + Agents 1–3). |
| 5 | N/A | Randomly select one enabled extender for staggered join and power it OFF using the PDU; leave the others ON. | Only the selected extender is powered OFF. |
| 6 | N/A | Power ON the selected extender. | The selected extender reconnects while the others remain active. |
| 7 | ReQuery `rbuscli get Device.WiFi.DataElements.Network.DeviceNumberOfEntries`. | N/A | Returns 4 (Controller + Agents 1–3). |
| 8 | Validate mesh ap configurations | N/A | Returns whether all services and configurations are enabled. |

---

# Test Case 6: EM_MultiAgentOnboarding_ControllerStability3Agents

## Objective

Verify that the Controller onboards 3 Agents (sequential or parallel) without crashing, hanging, or triggering an unintended service/process restart.

---

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Agent 1–3 | EasyMesh Agents |

---

## Pre-Requisites

1. Controller logging enabled (system log and EasyMesh/Multi-AP process log).
2. Baseline Controller process uptime/PID recorded before onboarding begins.
3. All 3 Agents factory-reset and ready to onboard.
4. Packet capture (tcpdump) tool available on Controller/backhaul, to be started for the full onboarding window and used for root-cause analysis of the CMDU sequence if a crash or restart occurs.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Number of Agents | 3 |
| Onboarding method | Sequential and/or parallel (per Test Case 1 / 2 procedure) |
| Monitored Controller process(es) | EasyMesh Controller / Multi-AP service process |
| Query object (responsiveness check) | `Device.WiFi.DataElements.Network.DeviceNumberOfEntries` |

---

## Test Procedure and Expected Results

| Step Number | Controller | Agent | Expected Result |
|-------------|-----------|-------|-----------------|
| 1 | Record baseline process PID and uptime of the Controller/Multi-AP service. | N/A | Baseline PID/uptime logged. |
| 2 | Onboard all 3 Agents . | Agents 1–3 onboard as described in Test Case 1/2. | All 3 Agents complete onboarding successfully. |
| 3 | Re-check the Controller/Multi-AP service PID and uptime after onboarding completes. | N/A | PID unchanged and uptime continuously increasing — confirms no crash/restart occurred. |
| 4 | Confirm Controller remains responsive to data-model queries throughout and after onboarding by running `rbuscli get Device.WiFi.DataElements.Network.DeviceNumberOfEntries`. | N/A | Query responds normally each time, with no timeout, and returns 4 at the end. |
| 5 | Validate mesh ap configurations | N/A | Returns whether all services and configurations are enabled. |

---

# Test Case 7: EM_MultiAgentOnboarding_ScalabilityOnboardingTime

## Objective

Verify that onboarding time and onboarding success rate remain consistent as the number of Agents onboarding to the Controller scales from 1 to 3.

---

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Agent 1–3 | EasyMesh Agents (onboarded incrementally: 1, then 2, then 3) |

---

## Pre-Requisites

1. Controller reset to a clean state before each scale point.
2. Packet capture (tcpdump) tool and/or timestamp capture available, to be started and stopped fresh at each scale point (from first AP-Autoconfiguration Search to final 1905 Ack per Agent).
3. Test repeated at each scale point (1, 2, 3 Agents) with the Controller reset between runs.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Scale points | 1, 2, 3Agents |
| Metric 1 | Per-Agent onboarding time (Search CMDU → final 1905 Ack) |
| Metric 2 | Onboarding success rate (successful onboardings / attempted onboardings) at each scale point |
| Query object (count, per scale point) | `Device.WiFi.DataElements.Network.DeviceNumberOfEntries` |

---

## Test Procedure and Expected Results

| Step Number | Controller | Agent | Expected Result |
|-------------|-----------|-------|-----------------|
| 1 | Reset Controller to a clean state (`DeviceNumberOfEntries` = 1). | Prepare 1 factory-reset Agent. | Controller topology has only itself; onboarding attempt begins. |
| 2 | Start packet capture for the 1-Agent scale point. | N/A | Capture is running for this scale point's onboarding window. |
| 3 | Record timestamp of first AP-Autoconfiguration Search received and timestamp of final 1905 Ack; after completion | Agent 1 onboards. | Onboarding time for the 1-Agent scale point recorded; onboarding succeeds |
| 4 | Stop packet capture for the 1-Agent scale point. | N/A | Capture file saved for this scale point. |
| 5 | Reset Controller; repeat with 2 Agents onboarding (sequential or parallel, as defined by test design) — starting a fresh packet capture at the beginning of this scale point and stopping it at the end (as in Steps 2 and 4), recording per-Agent onboarding time,  and success/failure. | Agents 1–2 onboard. | Onboarding times recorded for each Agent; both succeed; capture saved for this scale point. |
| 6 | Repeat Step 5 for 3 Agents, then 3 Agents, resetting the Controller and starting/stopping a fresh packet capture between each scale point. | Agents onboard per scale point. | Onboarding times and success/failure recorded for each Agent at each scale point; a capture file saved per scale point. |
| 7 | Compare average per-Agent onboarding time across all 4 scale points. | N/A | Average onboarding time remains within an acceptable, consistent range across scale points (no significant upward trend as Agent count increases). |
| 8 | Compare onboarding success rate across all 4 scale points. | N/A | Success rate remains 100% (or consistent with the defined pass criteria) at every scale point from 1 to 3 Agents. |

---

# Test Case 8: EM_MultiAgentOnboarding_OnboardingUnderClientTraffic

## Objective

Verify that onboarding additional Agents does not disturb an already-onboarded Agent that is carrying live client traffic: the client stays associated (no re-association) and traffic is not interrupted.


## Test Type

*Positive*


## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Agent 1 | EasyMesh Agent, already onboarded, serving the client |
| Agent 2–3 | EasyMesh Agents, factory-reset, onboarded during the test |
| Client | Wi-Fi client associated to a fronthaul BSS of an Agent |


## Pre-Requisites

1. Controller + Agents are already onboarded to the Controller.
2. Agents 2 and 3 are factory-reset (unconfigured / no prior credentials).
3. Device.WiFi.DataElements.Network.Device.{i}.WPS.Enable = true on each Agent (WPS-based onboarding enabled).
4. Controller and Agents share the same 1905.1 AL MAC-reachable backhaul medium (Ethernet/Wi-Fi).
5. The AL MAC address of each Agent is recorded beforehand (device label/local console) so that Device.{i}.ID values can be matched to a specific Agent. The Device.{i} index is NOT assumed to follow onboarding order.
6. tcpdump available locally on the Controller for CMDU verification.
7. Client is associated to an Agent 1 fronthaul BSS and a continuous traffic stream (e.g., iperf UDP or ICMP at 100 ms interval) runs between the Client and a server on the Controller side, with 0 packet loss before the test starts.


## Test Configuration

| Parameter | Value |
|-----------|-------|
| Number of Agents | 3 (1 existing + 2 new) |
| Onboarding order | Agent 2 → Agent 3 |
| Onboarding method | AP-Autoconfiguration Search/Response + WSC M1/M2 |
| Query object (count) | Device.WiFi.DataElements.Network.DeviceNumberOfEntries |
| Query object (STA count) | Device.WiFi.DataElements.Network.Device.{i}.Radio.{i}.BSS.{i}.STANumberOfEntries |
| Query object (STA MAC) | Device.WiFi.DataElements.Network.Device.{i}.Radio.{i}.BSS.{i}.STA.{i}.MACAddress |
| Query object (STA association age) | Device.WiFi.DataElements.Network.Device.{i}.Radio.{i}.BSS.{i}.STA.{i}.LastConnectTime |
| Traffic stream | Continuous UDP/ICMP, packet sequence logged on Client and server |


## Test Procedure and Expected Results

| Step Number | Controller | Agent | Expected Result |
|-------------|------------|-------|-----------------|
| 1 | Query `rbuscli getv Device.DHCPv4.Server.Pool.1.ClientNumberOfEntries` and Lastcontact time on Agent 1's serving BSS. Record baseline. Query `rbuscli get Device.WiFi.DataElements.Network.DeviceNumberOfEntries`. | N/A | DeviceNumberOfEntries = 2; baseline LastConnectTime recorded. |
| 2 | Retrive Client MAC `rbuscli get Device.DHCPv4.Server.Pool.{index}.Client.{sta_index}.Chaddr`| check it is connected to Agent 1 using `iw dev mld0 station dump` | Client should be connected to Agent 1 |
| 3 | N/A | start `iperf server` in agent | Traffic initiated in Client through `iperf` |
| 4 | N/A | Onboard Agent 2 | Agent 2 completes onboarding  DeviceNumberOfEntries = 3. |
| 5 | N/A| Repeat Step 5 for Agent 3. Power on Agent 3. | Agent 3 completes onboarding; DeviceNumberOfEntries = 4. |
| 6 | N/A | Validate mesh ap configurations for Agent 2 and Agent 3  | Returns whether all services and configurations are enabled. |
| 7 |Re-query the Step 2 STA objects on Agent 1 and retrieve MAC of client. | N/A | Same STA MAC still present so the Client did not re-associate. |
| 8 | N/A |  Stop iperf Server in Agent `kill -9` | Analyze zero packet loss |
---

# Test Case 9: EM_MultiAgentOnboarding_SSIDChangeDuringOnboarding

## Objective

Verify that when the Fronthaul SSID is changed on the Controller while a new Agent is mid-onboarding, the Agent and all existing Agents converge on the new SSID, with no Agent left on the old configuration.


## Test Type

*Positive*


## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Agent 1–2 | EasyMesh Agents, already onboarded |
| Agent 3 | EasyMesh Agent onboarded while the SSID change is issued |
| Client | Wi-Fi client associated to a fronthaul BSS of an Agent |


## Pre-Requisites

1. Controller + Agents 1–2 are already onboarded to the Controller (same procedure as EM_MultiAgentOnboarding_Sequential5Agents).
2. Agent 3 is factory-reset (unconfigured / no prior credentials).
3. Device.WiFi.DataElements.Network.Device.{i}.WPS.Enable = true on each Agent (WPS-based onboarding enabled).
4. Controller and Agents share the same 1905.1 AL MAC-reachable backhaul medium (Ethernet/Wi-Fi).
5. The AL MAC address of each Agent is recorded beforehand (device label/local console) so that Device.{i}.ID values can be matched to a specific Agent. The Device.{i} index is NOT assumed to follow onboarding order.
6. tcpdump available locally on the Controller for CMDU verification.
7. A fronthaul SSID instance Network.SSID.{i} (HaulType = Fronthaul) exists on the Controller; its index and Band are known.
8. A new SSID name and PassPhrase for the change are agreed beforehand.


## Test Configuration

| Parameter | Value |
|-----------|-------|
| Number of Agents | 3 (2 existing + 1 new) |
| Onboarding method | AP-Autoconfiguration Search/Response + WSC M1/M2 |
| Query object (network SSID table) | Device.WiFi.DataElements.Network.SSID.{i}.SSID / .Band / .HaulType |
| Query object (SSID table size) | Device.WiFi.DataElements.Network.SSIDNumberOfEntries |
| Command | Device.WiFi.DataElements.Network.SetSSID() — Input: SSID, PassPhrase, AddRemoveChange = Change, Band |
| Query object (fronthaul BSS) | Device.WiFi.DataElements.Network.Device.{i}.Radio.{i}.BSS.{i}.SSID / .BSSID |
| Query object (BSS change age) | Device.WiFi.DataElements.Network.Device.{i}.Radio.{i}.BSS.{i}.LastChange |


## Test Procedure and Expected Results

| Step Number | Controller | Agent | Expected Result |
|-------------|------------|-------|-----------------|
| 1 | N/A | Power off any one enabled extenders | Agent should be inactive |
| 2 | Query `rbuscli get Device.WiFi.DataElements.Network.DeviceNumberOfEntries`. | N/A | DeviceNumberOfEntries =3 |
| 3 | Query `rbuscli get Device.WiFi.DataElements.Network.SSID.{i}.SSID`, then `...Band` and `...HaulType` for the fronthaul entry| N/A |Retrieve SSID ,band and HaulType |
 | 4 | Query `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.BSS.{k}.SSID` and `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.BSS.{k}.BSSID` for the relevant fronthaul BSS instances on Agents 1–2. Record both values, keyed by Agent AL MAC, radio, and BSS. | N/A | Agents 1–2 show the same old SSID as the Network SSID; their BSSIDs are recorded for comparison in Step 7. |
| 5 | N/A | Power on Agent which is inactive  | Agent power on starts |
| 6 | Immediately trigger SSID change using GUI  with the new SSID| Agent  continues its onboarding. | SSID is changed. |
| 7 | Query `DeviceNumberOfEntries` | Agent  completes onboarding ; Active Agents  apply the changed SSID. | Agent completes onboarding; DeviceNumberOfEntries = 4 (no duplicate). |
| 8 | query `rbuscli get Device.WiFi.DataElements.Network.SSID.{i}.SSID`. | N/A | Network SSID, and the SSID of the corresponding BSS on Agents 1, 2 and 3, all show the NEW value; no Agent remains on the old SSID. |
| 9 | Query`rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{i}.BSS.{i}.SSID` for Agents 1, 2 and 3 and `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{i}.BSS.{i}.BSSID` for Agents 1–3 and compare with baseline (Agents 1–2). | N/A | BSSIDs for Agents 1–2 are unchanged (only the SSID changed). |
| 10 | N/A | Connect the Client to newly onboarded Agent fronthaul BSS using the new SSID and PassPhrase | Client associates; its MAC appears in newly onboarded Agent STA table. |

---

# Test Case 10: EM_MultiAgentOnboarding_ChannelChangeDuringAgentReboot

## Objective

Verify that when the Controller's operating channel is changed while a randomly selected enabled Agent is rebooting and rejoining the EasyMesh network, all Agents successfully converge on the updated channel configuration.

## Test Type

Positive

## Test Environment

| Component | Description |
|---|---|
| Controller | EasyMesh Controller |
| Agent 1–3 | EasyMesh Agents, already onboarded |
| Backhaul | Ethernet/Wi-Fi |
| Radio interface | `mld0` (MLO configuration) |

## Pre-Requisites

1. Controller and three Agents are already onboarded.
2. All Agents are operational and connected to the Controller.
3. `get_enabled_extenders()` function is available to retrieve enabled extenders.
4. Reboot functionality is available through `initialize.reboot_device()`.
5. Controller channel change can be triggered through GUI or supported configuration API.
6. The target channel is supported by the Controller and all Agents.
7. `iw` utility is available on the Controller and Agents.
8. The relevant MLD interface and link IDs are identified.

## Test Configuration

| Parameter | Value |
|---|---|
| Number of Agents | 3 |
| Extender selection | Random enabled extender |
| Reboot method | CLI |
| Interface | `mld0` |
| Channel verification | `iw dev mld0 info` |
| Original channel | Current operating channel |
| Target channel | Preselected supported channel |

## Test Procedure and Expected Results

| Step Number | Controller | Agent | Expected Result |
|---|---|---|---|
| 1 | Retrieve the list of enabled extenders using `get_enabled_extenders()` and randomly select one extender. | N/A | One enabled extender is randomly selected for reboot. |
| 2 | Execute `iw dev mld0 info` and record the channel, frequency, width and link ID for each MLD link. | Execute `iw dev mld0 info` on all enabled Agents and record the corresponding values. | Initial channel and frequency information is recorded for all devices. |
| 3 | Initiate reboot of the randomly selected extender using `initialize.reboot_device(reboot_device, "cli")`. | Selected Agent starts rebooting. | Selected Agent enters the reboot process. |
| 4 | While the selected Agent is rebooting/rejoining, trigger the operating channel change on the Controller using GUI or supported configuration API. | Selected Agent continues its reboot/rejoin process. | Controller successfully applies the new operating channel. |
| 5 | Verify the Controller's operating channel using `iw dev mld0 info`. | N/A | Controller reports the new channel and corresponding frequency for the selected link. |
| 6 | Wait for the selected Agent to become operational and reconnect to the Controller. | Selected Agent completes reboot and rejoins the network. | Selected Agent successfully reconnects. |
| 7 | Execute `iw dev mld0 info` on all three Agents and retrieve the channel and frequency for the selected link ID. | All Agents report their current MLD link information. | All Agents report the expected new operating channel and frequency. |
| 8 | Verify the final connectivity status of all three Agents. | All Agents maintain their Controller connection. | All three Agents are connected and operating with the expected channel configuration. |

---