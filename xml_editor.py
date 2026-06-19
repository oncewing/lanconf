import xml.etree.ElementTree as ET


def read_config(local_path):
    """
    Parse mobileap_cfg.xml and return dict of settings.
    Returns (dict, '') or (None, error_message).
    """
    try:
        tree = ET.parse(local_path)
        root = tree.getroot()
    except Exception as e:
        return None, f'XML 파싱 실패: {e}'

    def get(tag):
        el = root.find('.//' + tag)
        return el.text.strip() if el is not None and el.text else ''

    data = {
        'gw_ip':       get('APIPAddr'),
        'subnet':      get('SubNetMask'),
        'dhcp_enabled': get('EnableDHCPServer') == '1',
        'dhcp_start':  get('StartIP'),
        'dhcp_end':    get('EndIP'),
    }
    return data, ''


def modify_config(local_path, gw_ip, subnet, dhcp_enabled, dhcp_start, dhcp_end):
    """
    Parse mobileap_cfg.xml, update tags, write back.
    Returns (True, '') or (False, error_message).
    """
    try:
        tree = ET.parse(local_path)
        root = tree.getroot()
    except Exception as e:
        return False, f'XML 파싱 실패: {e}'

    tag_map = {
        'APIPAddr':        gw_ip,
        'SubNetMask':      subnet,
        'EnableDHCPServer': '1' if dhcp_enabled else '0',
        'StartIP':         dhcp_start,
        'EndIP':           dhcp_end,
    }

    missing = []
    for tag, value in tag_map.items():
        el = root.find('.//' + tag)
        if el is not None:
            el.text = value
        else:
            missing.append(tag)

    if missing:
        return False, f'태그를 찾을 수 없음: {", ".join(missing)}'

    try:
        tree.write(local_path, encoding='utf-8', xml_declaration=True)
    except Exception as e:
        return False, f'XML 저장 실패: {e}'

    return True, ''
