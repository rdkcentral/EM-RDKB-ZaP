## Test Case 1: EM_MLO_Initial_Configuration

### Objective

Verify that EM controller and connected extenders are properly configured and operational in the Multi-Link Operation (MLO) setup.

### Test Type

**Positive**

---

### Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | EasyMesh Agent |
| Network Topology | Hybrid topology |

---

### Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. The Controller and all Extenders are reachable over SSH.
3. The capture interface, IEEE 1905 filter, remote capture directory, and local capture directory are configured for the Controller and every Extender.
4. The AL MAC address and profile type are configured for the Controller, collocated Agent, and all Extenders.
5. `RDKBCLI` is available and accessible.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Network Topology | Controller and 3 Extenders in an active EasyMesh Hybrid topology |

---

### Test Procedure and Expected Results

| Step Number | Controller | Extender | Expected Result |
| ------------- | ------------ | ---------- | ----------------- |
| 1 | Verify that the multi ap controller having fronthaul and backhaul Multi-Link interfaces are properly configured and links are listed | N/A | Multi-Link configuration verified successfully |
| 2 | N/A | Verify that the extenders have fronthaul and backhaul Multi-Link interfaces properly configured and links are listed | Multi-Link configuration verified successfully |
| 3 | verify that sta interface created for each extender's connection | N/A | STA interface verified successfully |
| 4 | N/A | verify the multi link connection with parent device | Multi-Link connection with parent verified successfully |

---

## Test Case 2: EM_MLO_Client_Connectivity

### Objective

Verify that both Wifi7 and non-Wifi7 clients are able to connect and maintain connectivity through the EasyMesh network

### Test Type

**Positive**

---

### Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | EasyMesh Agents |
| Clients | Wifi7 and non-Wifi7 clients |
| Network Topology | Hybrid topology |

---

### Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. The Controller and all Extenders are reachable over SSH.
3. The capture interface, IEEE 1905 filter, remote capture directory, and local capture directory are configured for the Controller and every Extender.
4. The AL MAC address and profile type are configured for the Controller, collocated Agent, and all Extenders.
5. `RDKBCLI` is available and accessible.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Network Topology | Controller and 3 Extenders in an active EasyMesh Hybrid topology |

---

### Test Procedure and Expected Results

| Step Number | Controller | Extender | Clients | Expected Result |
| ------------- | ------------ | ---------- | ----------------- | --- |
| 1 | Start the packet capture using sniffer and capture for 2 minutes | N/A | N/A | Packet capture started successfully |
| 2 | Stop the packet capture after 2 minutes | N/A | N/A | Packet capture stopped successfully |
| 3 | verify that fronthaul vaps are broadcasting with 802.11be enabled | N/A | N/A | Fronthaul VAPs are broadcasting with 802.11be enabled successfully |
| 4 | start packet capture using sniffer | N/A | N/A | Packet capture started successfully |
| 5 | N/A | N/A | Connect both Wifi7 and non-Wifi7 clients to the EasyMesh network | Clients are able to connect successfully |
| 6 | Stop the packet capture after client connectivity verification | N/A | N/A | Packet capture stopped successfully |
| 7 | Verify that the Wi-Fi 7 client associating in MLO mode includes a Multi-Link element in its association request; do not require this element for non-Wi-Fi 7 clients. | N/A | N/A | The MLO client's association request contains a Multi-Link element; legacy clients can associate without it. |
| 8 | N/A | N/A | Verify the client connectivity | Clients are able to ping google.com successfully |

---

## Test Case 3: EM_MLO_Fronthaul_link_Verification

### Objective

Verify that enable/disable operations for individual radio on fronthaul are reflected correctly and client connectivity is maintained.

### Test Type

**Positive**

---

### Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | EasyMesh Agents |
| Clients | Wi-Fi7 clients |
| Network Topology | Hybrid topology |

---

### Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. The Controller and all Extenders are reachable over SSH.
3. The capture interface, IEEE 1905 filter, remote capture directory, and local capture directory are configured for the Controller and every Extender.
4. The AL MAC address and profile type are configured for the Controller, collocated Agent, and all Extenders.
5. `RDKBCLI` is available and accessible.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Network Topology | Controller and 3 Extenders in an active EasyMesh Hybrid topology |

---

### Test Procedure and Expected Results

| Step Number | Controller | Extender | Clients | Expected Result |
| ------------- | ------------ | ---------- | ----------------- | --- |
| 1 | N/A | N/A | Connect MLO clients to the fronthaul network | MLO clients connected successfully |
| 1 | Disable 2.4GHz fronthaul radio via `RDKBCLI` | N/A | N/A | Fronthaul radio disabled successfully |
| 2 | fronthaul mld should not list 2.4ghz link | fronthaul mld should not list 2.4ghz link | N/A | Fronthaul 2.4GHz link not available in controller and extenders |
| 3 | N/A | N/A | Verify that MLO clients are still connected and No packet loss is observed | MLO client connectivity maintained successfully |
| 4 | Enable 2.4GHz fronthaul radio via `RDKBCLI` | N/A | N/A | Fronthaul radio enabled successfully | 
| 5 | fronthaul mld should list 2.4ghz link | fronthaul mld should list 2.4ghz link | N/A | Fronthaul 2.4GHz link available in controller and extenders |
| 6 | N/A | N/A | Verify that MLO clients are still connected and No packet loss is observed | MLO client connectivity maintained successfully |
| 7 | Repeat steps 1 to 6 for 5GHz fronthaul radio | N/A | N/A | Fronthaul radio operations for 5GHz verified successfully |

---

## Test Case 4: EM_MLO_Backhaul_link_Verification

### Objective

Verify that enable/disable operations for individual radio on backhaul are reflected correctly and client connectivity is maintained.

### Test Type

**Positive**

---

### Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | EasyMesh Agents |
| Clients | Wifi clients connected to the network |
| Network Topology | Hybrid topology |

---

### Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. The Controller and all Extenders are reachable over SSH.
3. The capture interface, IEEE 1905 filter, remote capture directory, and local capture directory are configured for the Controller and every Extender.
4. The AL MAC address and profile type are configured for the Controller, collocated Agent, and all Extenders.
5. `RDKBCLI` is available and accessible.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Network Topology | Controller and 3 Extenders in an active EasyMesh Hybrid topology |

---

### Test Procedure and Expected Results

| Step Number | Controller | Extender | Clients | Expected Result |
| ------------- | ------------ | ---------- | ----------------- | --- |
| 1 | Disable 2.4GHz backhaul radio via `RDKBCLI` | N/A | N/A | backhaul radio disabled successfully |
| 2 | backhaul mld should not list 2.4ghz link | backhaul mld should not list 2.4ghz link | N/A | backhaul 2.4GHz link not available in controller and extenders |
| 3 | N/A | N/A | Verify that MLO clients are still connected and No packet loss is observed | MLO client connectivity maintained successfully |
| 4 | Enable 2.4GHz backhaul radio via `RDKBCLI` | N/A | N/A | backhaul radio enabled successfully | 
| 5 | backhaul mld should list 2.4ghz link | backhaul mld should list 2.4ghz link | N/A | backhaul 2.4GHz link available in controller and extenders |
| 6 | N/A | N/A | Verify that wifi clients are still connected and No packet loss is observed |  wifi client connectivity maintained successfully |
| 7 | Repeat steps 1 to 6 for 5GHz backhaul radio | N/A | N/A | backhaul radio operations for 5GHz verified successfully |

---

## Test Case 5: EM_MLO_WDS_Station_Interface_Verification

### Objective

Verify the WDS station interface creation on extender connection and deletion on extender disconnection.

### Test Type

**Positive**

---

### Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | EasyMesh Agents |
| Network Topology | Hybrid topology |

---

### Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. The Controller and all Extenders are reachable over SSH.
3. The capture interface, IEEE 1905 filter, remote capture directory, and local capture directory are configured for the Controller and every Extender.
4. The AL MAC address and profile type are configured for the Controller, collocated Agent, and all Extenders.
5. `RDKBCLI` is available and accessible.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Network Topology | Controller and 3 Extenders in an active EasyMesh Hybrid topology |

---

### Test Procedure and Expected Results

| Step Number | Controller | Extender | Clients | Expected Result |
| ------------- | ------------ | ---------- | ----------------- | --- |
| 1 | Verify that the WDS station interface is created on the parent device for the connected extender | N/A | N/A | WDS station interface created successfully on the parent device |
| 2 | N/A |  N/A | Verify the client connectivity | Clients are able to ping google.com successfully |
| 3 | Disconnect the extender from the parent device | N/A | N/A | Extender is disconnected successfully |
| 4 | N/A | Verify that the WDS station interface is deleted on the parent device after extender disconnection | N/A | WDS station interface deleted successfully on the parent device |
| 5 | N/A | Reconnect the extender to the parent EasyMesh network | N/A | Verify that extender is reconnected successfully |
| 6 | Verify that the WDS station interface is recreated on the parent device after extender reconnection | N/A | N/A | WDS station interface recreated successfully on the parent device |
| 7 | N/A |  N/A | Verify the client connectivity after extender reconnection | Clients are able to ping google.com successfully |

---

## Test Case 6: EM_MLO_Configuration_Verification

### Objective

Verify that the Controller sends the necessary configuration details to MLO-capable Extenders.

### Test Type

**Positive**

---

### Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | EasyMesh Agents |
| Network Topology | Hybrid topology |

---

### Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. The Controller and all Extenders are reachable over SSH.
3. The capture interface, IEEE 1905 filter, remote capture directory, and local capture directory are configured for the Controller and every Extender.
4. The AL MAC address and profile type are configured for the Controller, collocated Agent, and all Extenders.
5. `RDKBCLI` is available and accessible.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Network Topology | Controller and 3 Extenders in an active EasyMesh Hybrid topology |

---

### Test Procedure and Expected Results

| Step Number | Controller | Extender | Expected Result |
| ------------- | ------------ | ---------- | ----------------- |
| 1 | Start packet capture on the Controller | N/A | Packet capture started successfully on the Controller |
| 2 | N/A | reboot all the extenders | Extenders rebooted successfully |
| 3 | Wait for the extenders to come back online | N/A | Extenders are back online successfully |
| 4 | Wait for 60 second to ensure onboarding is complete | N/A | Onboarding completed successfully on all extenders |
| 5 | Stop packet capture on the Controller | N/A | Packet capture stopped successfully on the Controller |
| 6 | Check if packet capture contains Ap capability report message from all extenders | N/A | Packet capture contains Ap capability report message from all extenders successfully |
| 7 | verify mlo capability in wifi7 agent capabilities tlv (from Ap capability report) | N/A | Skip the devices which do not support MLO capability |
| 8 | verify the presence of Ap Autoconfiguration wsc message with m2 to the Extenders which support MLO capability | N/A | Ap Autoconfiguration wsc message with m2 is present for all Extenders successfully |
| 9 | verify the presence of Backhaul STA MLD Configuration TLV and Agent AP MLD Configuration TLV | N/A | Backhaul STA MLD Configuration TLV and Agent AP MLD Configuration TLV are present in Ap Autoconfiguration message with m2 (to all MLO-capable Extenders) successfully |

---
