import requests
import streamlit as st
import xml.etree.ElementTree as ET
import pandas as pd
import re


SOAP_NS = "{http://schemas.xmlsoap.org/soap/envelope/}"

DEBUG_WITSML = True
# =========================================================
# SAFE XML PARSER
# =========================================================
def _safe_parse_xml(xml_text):
    try:
        return ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise Exception(
            f"XML Parse Error: {e}\n\nResponse snippet:\n{xml_text[:500]}"
        )

# =========================================================
# CONFIG FOR WITSML VERSIONS
# =========================================================
def _get_witsml_config(version):

    # 🔥 SOAPAction universal (paling kompatibel)
    soap_action = "http://www.witsml.org/message/120/WMLS_GetFromStore"

    if version == "1.4.1.1":
        return {
            "ns": "http://www.witsml.org/schemas/1series",
            "soap_action": soap_action
        }
    else:
        return {
            "ns": "http://www.witsml.org/schemas/131",
            "soap_action": soap_action
        }

# =========================================================
# GET WELLS WITH FALLBACK (FOR PETROVAULT)
# =========================================================
def get_wells_fallback(url, username, password, version):

    cfg = _get_witsml_config(version)

    query_xml = f"""
    <wells xmlns="{cfg['ns']}">
        <well/>
    </wells>
    """

    soap = _build_soap_envelope("well", query_xml)

    xml = _witsml_request(url, username, password, soap, cfg["soap_action"])

    root = _safe_parse_xml(xml)
    ns = _get_ns(root)

    data = []

    for i, well in enumerate(root.findall(f".//{ns}well")):
        uid = well.attrib.get("uid")
        name = well.find(f"{ns}name")

        data.append({
            "well_name": name.text if name is not None else f"Well_{i}",
            "uid": uid
        })

    return pd.DataFrame(data)

# =========================================================
# GET WELLS WITH SMART DETECTION (FALLBACK PETROVAULT)
# =========================================================
def get_wells_smart(url, username, password, version):

    cap = get_capabilities(url, username, password)
    server_type = detect_witsml_server(cap)

    print(f"🔥 Detected server: {server_type}")

    # 🔥 PETROVAULT FIX
    if server_type == "petrovault":
        st.warning("⚠️ PetroVault tidak support browsing wells.\nGunakan input UID manual.")

        # 👉 UI fallback
        uid_input = st.text_input("Masukkan Well UID")

        if uid_input:
            return pd.DataFrame([{
                "well_name": uid_input,
                "uid": uid_input
            }])

        return pd.DataFrame(columns=["well_name", "uid"])

    # =========================
    # STANDARD MODE
    # =========================
    try:
        return get_wells(url, username, password, version)

    except Exception:
        try:
            return get_wells_fallback(url, username, password, version)
        except:
            return pd.DataFrame(columns=["well_name", "uid"])

# =========================================================
# DETECT WITSML SERVER TYPE (PETROVAULT, PETREL, OPENWORKS)
# =========================================================
def detect_witsml_server(cap_xml: str):

    cap_xml_lower = cap_xml.lower()

    if "petrovault" in cap_xml_lower:
        return "petrovault"

    if "petrel" in cap_xml_lower:
        return "petrel"

    if "openworks" in cap_xml_lower:
        return "openworks"

    return "unknown"

# =========================================================
# AUTO DETECT NAMESPACE
# =========================================================
def _get_ns(root):
    if root.tag.startswith("{"):
        return root.tag.split("}")[0] + "}"
    return ""

# =========================================================
# GET CAPABILITIES (FOR DEBUGGING)
# =========================================================
def get_capabilities(url, username, password):

    soap = """<?xml version="1.0" encoding="utf-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
  <soap:Body>
    <WMLS_GetCap xmlns="http://www.witsml.org/message/120">
    </WMLS_GetCap>
  </soap:Body>
</soap:Envelope>
"""

    response = requests.post(
        url,
        data=soap,
        headers={
            "Content-Type": "text/xml; charset=utf-8",
            "SOAPAction": "http://www.witsml.org/message/120/WMLS_GetCap"
        },
        auth=(username, password)
    )

    print("\n===== CAPABILITIES =====")
    print(response.text)
    return response.text

# =========================================================
# BUILD SOAP ENVELOPE
# =========================================================
def _build_soap_envelope(wml_type, query_xml, is_petrovault=False):

    capabilities = ""
    if is_petrovault:
        capabilities = """
        <CapabilitiesIn>
            <dataPartition>PetroVault</dataPartition>
        </CapabilitiesIn>
        """

    return f"""<?xml version="1.0" encoding="utf-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
  <soap:Body>
    <WMLS_GetFromStore xmlns="http://www.witsml.org/message/120">
      <WMLtypeIn>{wml_type}</WMLtypeIn>
      <QueryIn><![CDATA[{query_xml}]]></QueryIn>
      <OptionsIn>returnElements=all;maxReturnNodes=10000</OptionsIn>
      {capabilities}
    </WMLS_GetFromStore>
  </soap:Body>
</soap:Envelope>
"""

# =========================================================
# CORE REQUEST (ROBUST)
# =========================================================
def _witsml_request(url, username, password, soap_body, soap_action):

    headers = {
        "Content-Type": "text/xml; charset=utf-8",
        "SOAPAction": soap_action,
        "Accept": "text/xml"
    }

    if DEBUG_WITSML:
        print("\n===== SOAP REQUEST =====")
        print(soap_body[:1000])

    response = requests.post(
        url,
        data=soap_body,
        headers=headers,
        auth=(username, password),
        timeout=60
    )

    if DEBUG_WITSML:
        print("\n===== HTTP STATUS =====")
        print(response.status_code)

        print("\n===== RAW RESPONSE 2000 =====")
        print(response.text[:2000])

        print("\n===== SOAP REQUEST =====")
        print(soap_body)

        print("\n===== RAW RESPONSE 1000 =====")
        print(response.text[:1000])

    if response.status_code == 401:
        raise Exception("❌ Unauthorized → username/password salah")

    if response.status_code == 404:
        raise Exception(f"❌ 404 Not Found → URL salah:\n{url}")

    if response.status_code != 200:
        raise Exception(f"❌ HTTP {response.status_code}:\n{response.text[:300]}")

    text = response.text.strip()

    if not text:
        raise Exception("Empty response from WITSML server")

    if "<html" in text.lower():
        raise Exception("Server returned HTML → endpoint salah / auth issue")

    root = _safe_parse_xml(text)

    fault = root.find(".//faultstring")
    if fault is not None:
        raise Exception(f"SOAP Fault:\n{fault.text}")

    body = root.find(f"{SOAP_NS}Body")
    if body is None:
        raise Exception("Invalid SOAP response (no Body)")

    inner_xml = None

    for elem in body.iter():
        if elem.text and "<" in elem.text:
            inner_xml = elem.text.strip()
            break

        if list(elem):
            inner_xml = ET.tostring(elem[0], encoding="unicode")
            break

    if inner_xml is None:
        raise Exception("❌ Cannot extract WITSML XML")

    if "<Result" in text:
        result = re.search(r"<Result.*?>(.*?)</Result>", text)
        msg = re.search(r"<SuppMsgOut.*?>(.*?)</SuppMsgOut>", text)

        print("\n===== WITSML ERROR =====")
        print("Result:", result.group(1) if result else "N/A")
        print("Message:", msg.group(1) if msg else "N/A")
        print("👉 CHECK QUERY XML:")
        print(soap_body)

    if DEBUG_WITSML:
        print("\n===== PARSED INNER XML 2000 =====")
        print(inner_xml[:2000])

        print("\n===== PARSED INNER XML 1000 =====")
        print(inner_xml[:1000])

    if "<Result" in text and "<Result xsi:type" in text:
        result = re.search(r"<Result.*?>(.*?)</Result>", text)
        if result and result.group(1) != "1":
            print("⚠️ WITSML FAILURE DETECTED")

    return inner_xml


# =========================================================
# GENERIC QUERY BUILDER (AUTO NS)
# =========================================================
def _build_query(root_tag, inner_xml, ns_uri):
    return f"""
    <{root_tag} xmlns="{ns_uri}">
        {inner_xml}
    </{root_tag}>
    """


# =========================================================
# GET WELLS
# =========================================================
def get_wells(url, username, password, version):

    cfg = _get_witsml_config(version)

    # ✅ PETROVAULT SAFE QUERY (WAJIB ADA FIELD)
    query_xml = f"""
    <wells xmlns="{cfg['ns']}">
        <well>
            <name>*</name>
        </well>
    </wells>
    """

    soap = _build_soap_envelope("well", query_xml)

    xml = _witsml_request(
        url, username, password,
        soap,
        cfg["soap_action"]
    )

    if not xml:
        return pd.DataFrame(columns=["well_name", "uid"])

    root = _safe_parse_xml(xml)
    ns = _get_ns(root)

    wells = root.findall(f".//{ns}well") or root.findall(".//well")

    data = []

    for i, well in enumerate(wells):
        name_el = well.find(f"{ns}name")
        uid = (well.attrib.get("uid") or "").strip()
        name = (name_el.text or "").strip() if name_el is not None else ""

        # 🚨 SKIP TEMPLATE PETROVAULT
        if uid == "" and name == "":
            continue

        # 🚨 SKIP EMPTY UID (petrovault dummy)
        if uid == "":
            continue

        well_name = name if name else f"Well_{uid}"

        data.append({
            "well_name": well_name,
            "uid": uid
        })

    df = pd.DataFrame(data)

    if DEBUG_WITSML:
        print("\n===== FINAL WELLS =====")
        print(df)

    return df


# =========================================================
# GET WELLBORES
# =========================================================
def get_wellbores(url, username, password, well_uid, version):

    cfg = _get_witsml_config(version)

    query_xml = _build_query(
        "wellbores",
        f'''
        <wellbore uidWell="{well_uid}">
            <name>*</name>
        </wellbore>
        ''',
        cfg["ns"]
    )

    soap = _build_soap_envelope("wellbore", query_xml)

    xml = _witsml_request(
        url, username, password,
        soap,
        cfg["soap_action"]
    )

    if not xml:
        return pd.DataFrame()

    root = _safe_parse_xml(xml)
    ns = _get_ns(root)

    data = []

    for wb in root.findall(f".//{ns}wellbore"):
        name_el = wb.find(f"{ns}name")
        uid = (wb.attrib.get("uid") or "").strip()
        name = (name_el.text or "").strip() if name_el is not None else ""

        if uid == "":
            continue

        data.append({
            "wellbore_name": name if name else f"WB_{uid}",
            "uid": uid
        })

    return pd.DataFrame(data)


# =========================================================
# GET LOG LIST
# =========================================================
def get_log_list(url, username, password, well_uid, wellbore_uid, version):

    cfg = _get_witsml_config(version)

    query_xml = _build_query(
        "logs",
        f'''
        <log uidWell="{well_uid}" uidWellbore="{wellbore_uid}">
            <name>*</name>
        </log>
        ''',
        cfg["ns"]
    )

    soap = _build_soap_envelope("log", query_xml)

    xml = _witsml_request(url, username, password, soap, cfg["soap_action"])

    root = _safe_parse_xml(xml)
    ns = _get_ns(root)

    data = []

    for log in root.findall(f".//{ns}log"):
        name_el = log.find(f"{ns}name")
        uid = (log.attrib.get("uid") or "").strip()
        name = (name_el.text or "").strip() if name_el is not None else ""

        # 🚨 SKIP dummy
        if uid == "":
            continue

        data.append({
            "log_name": name if name else f"Log_{uid}",
            "uid": uid
        })

    return pd.DataFrame(data)


# =========================================================
# GET TRAJECTORY
# =========================================================
def get_trajectory(url, username, password, well_uid, wellbore_uid, version):

    cfg = _get_witsml_config(version)

    query_xml = _build_query(
        "trajectorys",
        f'<trajectory uidWell="{well_uid}" uidWellbore="{wellbore_uid}"><trajectoryStation/></trajectory>',
        cfg["ns"]
    )

    soap = _build_soap_envelope("trajectory", query_xml)

    xml = _witsml_request(
        url, username, password,
        soap,
        cfg["soap_action"]
    )

    if not xml:
        return pd.DataFrame()

    root = _safe_parse_xml(xml)
    ns = _get_ns(root)

    rows = []

    for st in root.findall(f".//{ns}trajectoryStation"):

        def get_val(tag):
            el = st.find(f"{ns}{tag}")
            return float(el.text) if el is not None and el.text else None

        rows.append({
            "MD": get_val("md"),
            "TVD": get_val("tvd"),
            "INCL": get_val("incl"),
            "AZI": get_val("azi"),
        })

    return pd.DataFrame(rows)

# =========================================================
# GET LOG DATA
# =========================================================
def get_logs(url, username, password, well_uid, wellbore_uid, log_uid, version):

    cfg = _get_witsml_config(version)

    query_xml = _build_query(
        "logs",
        f'''
        <log uid="{log_uid}" uidWell="{well_uid}" uidWellbore="{wellbore_uid}">
            <logCurveInfo/>
            <logData/>
        </log>
        ''',
        cfg["ns"]
    )

    soap = _build_soap_envelope("log", query_xml)

    xml = _witsml_request(
        url, username, password,
        soap,
        cfg["soap_action"]
    )

    if not xml:
        return pd.DataFrame()

    root = _safe_parse_xml(xml)
    ns = _get_ns(root)

    rows = []
    cols = []

    for log in root.findall(f".//{ns}log"):

        for c in log.findall(f"{ns}logCurveInfo"):
            m = c.find(f"{ns}mnemonic")
            if m is not None:
                cols.append(m.text)

        for ld in log.findall(f"{ns}logData"):

            if not ld.text:
                continue

            for ld in log.findall(f"{ns}logData"):

                for d in ld.findall(f"{ns}data"):
                    if d.text:
                        rows.append(d.text.split(","))

    df = pd.DataFrame(rows)

    if cols and len(cols) == df.shape[1]:
        df.columns = cols

    return df