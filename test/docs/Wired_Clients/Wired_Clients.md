

# EasyMesh Wired Clients Test Plan

## Test Topology

Controller and enabled EasyMesh Extenders with wired LAN clients attached
through Ethernet.

# Test Case 1: EM_WiredClient_Association_Discovery

## Objective

Verify that every enabled wired LAN client is detected, obtains a valid IPv4
address, and appears in the expected EasyMesh network topology.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller and LAN gateway |
| Extenders | Enabled EasyMesh Agents |
| Wired Clients | LAN clients attached through Ethernet |
| Network Topology | Controller and enabled Extenders in an active EasyMesh topology |

---

## Pre-Requisites

1. Controller and enabled Extenders are onboarded and reachable.
2. Each wired client is physically connected to the intended mesh device.
3. Controller LAN and Extender LAN interfaces are operational.
4. Wired LAN clients are enabled in `infra.yaml`.
5. DHCP service is operational.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Wired Client Configuration | `*_lan_client_*` entries in `infra.yaml` |
| Data Interface | `data_iface` configured for each LAN client |
| Addressing | DHCP |
| Validation Scope | Controller and every enabled Extender |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Wired Client | Expected Result |
|-------------|------------|-----------|--------------|-----------------|
| 1 | Verify LAN bridge and DHCP service are active. | Verify LAN interfaces are active. | Verify Ethernet link is UP. | LAN service is available and the cable link is established. |
| 2 | Enumerate enabled wired clients. | Map each client to its owning Extender or Controller. | Release and renew DHCP lease. | Each wired client receives an address from the expected subnet. |
| 3 | Read the bridge or station MAC table. | Read the LAN bridge or station MAC table. | Report its MAC address. | The client MAC is visible on the directly attached mesh device. |
| 4 | Validate topology and LAN forwarding state. | Validate the client-facing LAN interface. | Ping the Controller bridge gateway. | Gateway and LAN connectivity are reachable. |

---

# Test Case 2: EM_WiredClient_MAC_Association

## Objective

Verify that a wired client's MAC address is associated with the correct
Controller or Extender owning the physical Ethernet link.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller and LAN gateway |
| Extenders | Enabled EasyMesh Agents |
| Wired Clients | LAN clients with configured MAC addresses |
| Network Topology | Controller and enabled Extenders in an active EasyMesh topology |

---

## Pre-Requisites

1. Test Case 1 passes.
2. Wired client MAC addresses are configured in `infra.yaml`.
3. The mesh bridge station table is accessible on Controller and Extenders.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Measured Metric | Wired client MAC-to-device ownership mapping |
| Pass Condition | Client MAC appears only on its expected mesh device |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Wired Client | Expected Result |
|-------------|------------|-----------|--------------|-----------------|
| 1 | Capture bridge station MACs. | Capture bridge station MACs. | Remain connected. | MAC tables are collected successfully. |
| 2 | Match configured wired client MACs. | Match configured wired client MACs. | N/A | Every configured client MAC is found. |
| 3 | Compare owner with the physical topology. | Report owning LAN interface. | N/A | Each MAC is associated with exactly its expected owning device. |
| 4 | Repeat after cable reconnect. | Repeat after cable reconnect. | Disconnect and reconnect Ethernet. | Ownership is restored without stale or duplicate mappings. |

---

# Test Case 3: EM_WiredClient_IP_Connectivity

## Objective

Verify wired clients can reach the Controller gateway, a remote LAN peer,
and the WAN according to testbed network policy.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller and LAN gateway |
| Extenders | Enabled EasyMesh Agents |
| Wired Clients | LAN clients with valid DHCP addresses |
| Network Topology | Controller and enabled Extenders in an active EasyMesh topology |

---

## Pre-Requisites

1. Wired clients have DHCP addresses.
2. Controller WAN connectivity is operational.
3. A valid remote LAN peer or WAN target is configured.
4. ICMP and required test traffic are permitted.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Ping Targets | Controller bridge gateway, LAN peer, WAN target |
| Packet Count | 10 or configured stability count |
| Acceptable Packet Loss | 0% |

---

## Test Procedure and Expected Results

| Step Number | Controller | Wired Client | Expected Result |
|-------------|------------|--------------|-----------------|
| 1 | Record bridge gateway IP. | Verify route and default gateway. | Client routing information is valid. |
| 2 | Monitor gateway availability. | Ping Controller bridge gateway. | Gateway replies with 0% packet loss. |
| 3 | Allow LAN forwarding. | Ping a wired or wireless peer across the mesh. | Peer is reachable across the LAN or mesh. |
| 4 | Allow WAN forwarding. | Ping configured WAN target. | Internet or WAN target is reachable when configured. |

---

# Test Case 4: EM_WiredClient_Traffic_Throughput

## Objective

Verify that wired clients can sustain TCP and UDP traffic through the
Controller or Extender path.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller or Server | TCP/UDP traffic server and EasyMesh Controller |
| Extenders | Enabled EasyMesh Agents |
| Wired Clients | LAN clients used as traffic endpoints |
| Network Topology | Controller and enabled Extenders in an active EasyMesh topology |

---

## Pre-Requisites

1. IP connectivity passes.
2. `iperf3` is available on the wired client and server.
3. Firewall rules permit the configured test ports.
4. Minimum throughput threshold is defined for the test environment.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Protocols | TCP and UDP |
| Traffic Direction | Upstream and downstream |
| Measurement Tool | `iperf3` |
| Pass Condition | No iperf error and throughput at or above the testbed threshold |

---

## Test Procedure and Expected Results

| Step Number | Controller or Server | Wired Client | Expected Result |
|-------------|----------------------|--------------|-----------------|
| 1 | Start TCP server. | Run TCP upstream test. | Client traffic reaches the server and throughput is reported. |
| 2 | Start TCP server. | Run TCP downstream test. | Server traffic reaches the wired client and throughput is reported. |
| 3 | Start UDP server. | Run UDP upstream test. | Packet loss, jitter, and throughput are within thresholds. |
| 4 | Start UDP server. | Run UDP downstream test. | Packet loss, jitter, and throughput are within thresholds. |

---

# Test Case 5: EM_WiredClient_Connection_Stability

## Objective

Verify wired client MAC ownership, IP address, gateway reachability, and LAN
connectivity remain stable over the configured endurance period.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller and LAN gateway |
| Extenders | Enabled EasyMesh Agents |
| Wired Clients | LAN clients under observation |
| Network Topology | Controller and enabled Extenders in an active EasyMesh topology |

---

## Pre-Requisites

1. Wired client discovery and traffic tests pass.
2. Stability duration and polling interval are configured.
3. Controllers and Extenders remain online.
4. Ping or traffic monitoring is available.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Test Duration | Configured endurance duration |
| Poll Interval | Configured stability polling interval |
| Measured Metrics | Client MAC owner, DHCP address, gateway ping, packet loss |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extender | Wired Client | Expected Result |
|-------------|------------|----------|--------------|-----------------|
| 1 | Capture baseline client MAC and IP ownership. | Capture baseline LAN interface state. | Capture baseline IP, gateway route, and ping result. | Baseline values are valid and stable. |
| 2 | Poll every configured interval. | Poll its LAN bridge state. | Ping the gateway and configured peer at every interval. | Client remains associated and gateway reachability is maintained. |
| 3 | Compare final ownership and IP state with baseline. | Compare final MAC and LAN state. | Record final route and ping result. | IP and ownership remain correct with no packet loss. |

---

# Test Case 6: EM_WiredClient_Recovery

## Objective

Verify that wired clients recover after Ethernet link reset, DHCP renewal,
Extender reboot, or Controller reboot.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller and LAN gateway |
| Extenders | Enabled EasyMesh Agents |
| Wired Clients | LAN clients used for recovery validation |
| Network Topology | Controller and enabled Extenders in an active EasyMesh topology |

---

## Pre-Requisites

1. Wired client configuration and ownership are recorded.
2. Controller and Extenders are reachable.
3. Recovery KPI limits are configured.
4. A successful baseline ping is established.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Recovery Events | Ethernet disconnect/reconnect, DHCP renewal, device reboot |
| Measured Metrics | Recovery time, MAC ownership, IP address, ping response |
| Pass Condition | Connectivity returns within the configured KPI |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extender | Wired Client | Expected Result |
|-------------|------------|----------|--------------|-----------------|
| 1 | Record baseline topology and client reachability. | Record baseline LAN link and bridge state. | Record IP address and MAC address. | Recovery baseline is complete. |
| 2 | Reboot or reset the target mesh device, or initiate DHCP renewal. | Re-establish services and LAN forwarding. | Disconnect/reconnect cable or renew DHCP if requested. | The test action completes successfully. |
| 3 | Monitor client MAC ownership and address restoration. | Monitor LAN link and forwarding state. | Ping the gateway continuously or at recovery completion. | Recovery completes within KPI and connectivity resumes. |
| 4 | Compare recovered state with baseline. | Compare bridge state and ownership. | Report final IP and reachability. | MAC/IP ownership is restored and gateway is reachable. |

---
