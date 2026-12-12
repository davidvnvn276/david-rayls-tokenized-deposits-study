"""Decode the two recorded bridge packets and reconcile selected explorer events."""
import argparse
import copy
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys

from keccak256 import keccak

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "evidence" / "bridge_observations.json"
ZERO = "0x" + "0" * 40

def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def from_hex(value, n=None):
    require(isinstance(value, str) and value.startswith("0x"), "unprefixed hex")
    result = bytes.fromhex(value[2:])
    require(n is None or len(result) == n, f"expected {n} bytes, got {len(result)}")
    return result

def digest(data):
    return "0x" + keccak(data).hex()

def event_topic(signature):
    return digest(signature.encode("ascii"))

SIG = {
    "transfer": "Transfer(address,address,uint256)",
    "packet": "PacketSent(bytes,bytes,address)",
    "oft_sent": "OFTSent(bytes32,uint32,address,uint256,uint256)",
    "oft_received": "OFTReceived(bytes32,uint32,address,uint256)",
}

def integer(data):
    return int.from_bytes(data, "big")

def word(value):
    return int(value).to_bytes(32, "big")

def address(data):
    if len(data) == 32:
        require(data[:12] == bytes(12), "not a padded EVM address")
        data = data[12:]
    require(len(data) == 20, "invalid address length")
    return "0x" + data.hex()

def canon(value):
    return address(from_hex(value, 20))

def event_check(row, kind, emitter):
    require(canon(row["emitter"]) == canon(emitter), f"{kind}: wrong emitter")
    require(row["topic0"] == event_topic(SIG[kind]), f"{kind}: wrong signature")

def decoded_event_data(row, kind):
    if kind == "transfer":
        return word(row["amount"])
    if kind == "oft_sent":
        return word(row["dst_eid"]) + word(row["amount_sent_ld"]) + word(row["amount_received_ld"])
    if kind == "oft_received":
        return word(row["src_eid"]) + word(row["amount_received_ld"])
    raise ValueError("unknown fixed event ABI")

def verify_observed_hex(row, kind):
    if "data_hex" in row:
        require(from_hex(row["data_hex"]) == decoded_event_data(row, kind), f"{kind}: explorer hex differs")

def packet_decode(encoded_payload):
    # PacketV1 header: version, nonce, source EID, source app, destination EID,
    # destination app. Then a GUID and a plain 32-byte recipient + 8-byte amount.
    b = from_hex(encoded_payload, 153)
    require(b[0] == 1, "not a v1 packet")
    guid = digest(b[1:81])
    require(guid == "0x" + b[81:113].hex(), "packet GUID does not reconstruct")
    return {
        "guid": guid, "nonce": integer(b[1:9]), "src_eid": integer(b[9:13]),
        "src_app": address(b[13:45]), "dst_eid": integer(b[45:49]),
        "dst_app": address(b[49:81]), "to": address(b[113:145]),
        "amount_sd": integer(b[145:153]),
    }

def display_units(raw, decimals):
    hi, lo = divmod(raw, 10 ** decimals)
    return str(hi) if lo == 0 else f"{hi}.{lo:0{decimals}d}".rstrip("0")

def reconcile(row, registry):
    src, dst, scan = row["source"], row["destination"], row["layerzero_scan"]
    s, d = registry[src["chain"]], registry[dst["chain"]]
    require(src["chain"] != dst["chain"], "expected two different chains")
    require(src["status"] == dst["status"] == "success", "unsuccessful receipt in saved observation")
    for side in (src, dst):
        from_hex(side["tx"], 32)
        require(int(side["block"]) > 0, "missing block")
    st, dt, sent, recv, pkt = src["transfer"], dst["transfer"], src["oft_sent"], dst["oft_received"], src["packet"]
    for event, kind, emitter in (
        (st, "transfer", s["token_contract"]), (dt, "transfer", d["token_contract"]),
        (sent, "oft_sent", s["oft_app"]), (recv, "oft_received", d["oft_app"]),
        (pkt, "packet", s["layerzero_endpoint"]),
    ):
        event_check(event, kind, emitter)
        if kind != "packet":
            verify_observed_hex(event, kind)
    p = packet_decode(pkt["encoded_payload"])
    require((p["src_eid"], p["dst_eid"]) == (s["layerzero_eid"], d["layerzero_eid"]), "wrong packet EIDs")
    require((p["src_app"], p["dst_app"]) == (canon(s["oft_app"]), canon(d["oft_app"])), "wrong packet applications")
    require(scan["status"] == "Delivered" and (scan["source_tx"], scan["destination_tx"]) == (src["tx"], dst["tx"]), "wrong LayerZero Scan pair")
    require(int(scan["nonce"]) == p["nonce"], "different LayerZero Scan nonce")
    require(sent["guid"] == recv["guid"] == scan["guid"] == p["guid"], "different OFT GUID")
    require((sent["dst_eid"], recv["src_eid"]) == (d["layerzero_eid"], s["layerzero_eid"]), "wrong OFT event EID")
    require(canon(recv["to"]) == canon(dt["to"]) == p["to"], "wrong credited recipient")
    require(canon(st["from"]) == canon(sent["from"]), "wrong debited address")
    src_ledger, dst_ledger = (canon(st["from"]), canon(st["to"])), (canon(dt["from"]), canon(dt["to"]))
    if (src["chain"], dst["chain"]) == ("Polygon", "Rayls"):
        require(row["id"] == "polygon_to_rayls", "wrong direction label")
        require(src_ledger[1] == canon(s["oft_app"]) and dst_ledger[0] == ZERO, "expected lock then mint")
    else:
        require((src["chain"], dst["chain"], row["id"]) == ("Rayls", "Polygon", "rayls_to_polygon"), "wrong direction label")
        require(src_ledger[1] == ZERO and dst_ledger[0] == canon(d["oft_app"]), "expected burn then release")
    require(s["shared_decimals"] == d["shared_decimals"], "different shared decimal scale")
    src_scale, dst_scale = (10 ** (n["local_decimals"] - n["shared_decimals"]) for n in (s, d))
    source_amount = p["amount_sd"] * src_scale
    destination_amount = p["amount_sd"] * dst_scale
    # For these two observed examples, the packet amount and both OFT amount fields matched.
    require(source_amount == int(st["amount"]) == int(sent["amount_sent_ld"]) == int(sent["amount_received_ld"]), "source amount mismatch")
    require(destination_amount == int(dt["amount"]) == int(recv["amount_received_ld"]), "destination amount mismatch")
    amount = display_units(source_amount, s["local_decimals"])
    require(amount == row["display_amount"] == display_units(destination_amount, d["local_decimals"]), "wrong display amount")
    seconds = int((datetime.fromisoformat(dst["timestamp"]) - datetime.fromisoformat(src["timestamp"])).total_seconds())
    require(seconds >= 0, "unexpected block timestamp order")
    return {"case":row["id"], "guid":p["guid"], "nonce":p["nonce"], "packet_shared_amount":p["amount_sd"],
            "source_raw":str(source_amount), "destination_raw":str(destination_amount),
            "amount":amount, "timestamp_difference_seconds":seconds}

def expected_failure(original, registry, label, mutate, expected):
    case = copy.deepcopy(original)
    mutate(case)
    try:
        reconcile(case, registry)
    except ValueError as exc:
        require(expected in str(exc), f"{label}: failed for the wrong check: {exc}")
        return label
    raise ValueError(f"{label}: mutation was not rejected")

def flip_packet_byte(case, position):
    packet = case["source"]["packet"]
    b = bytearray(from_hex(packet["encoded_payload"]))
    b[position] ^= 1
    packet["encoded_payload"] = "0x" + b.hex()

def run_controls(lock, release, registry):
    return [
        expected_failure(lock, registry, "changed destination GUID", lambda x:x["destination"]["oft_received"].update(guid="0x"+"ab"*32), "different OFT GUID"),
        expected_failure(release, registry, "changed packet nonce under retained GUID", lambda x:flip_packet_byte(x,8), "packet GUID does not reconstruct"),
        expected_failure(release, registry, "changed payload amount under unchanged GUID", lambda x:flip_packet_byte(x,152), "source amount mismatch"),
        expected_failure(release, registry, "substituted a real USDr fee Transfer", lambda x:x["source"].update(transfer=x["source"]["other_asset_transfer"]), "transfer: wrong emitter"),
        expected_failure(release, registry, "changed Polygon Transfer amount by one base unit", lambda x:x["destination"]["transfer"].update(amount=str(int(x["destination"]["transfer"]["amount"])+1)), "destination amount mismatch"),
        expected_failure(release, registry, "changed Polygon Transfer recipient", lambda x:x["destination"]["transfer"].update(to="0x"+"ab"*20), "wrong credited recipient"),
    ]

def verify_manifest():
    file = ROOT / "SHA256SUMS.txt"
    lines = file.read_text("utf-8").splitlines()
    tracked = set()
    for line in lines:
        digest_hex, name = line.split("  ", 1)
        relative = Path(name)
        require(not relative.is_absolute() and ".." not in relative.parts and name not in tracked, "bad manifest path")
        require(sha256((ROOT / relative).read_bytes()).hexdigest() == digest_hex, f"bad SHA-256: {name}")
        tracked.add(name)
    require(tracked >= {"verify.py","keccak256.py","evidence/bridge_observations.json","README.md"}, "missing core manifest entries")
    return len(tracked)

def load_data():
    return json.loads(DATA.read_text("utf-8"))

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true", help="print machine-readable reconciliation results")
    args = ap.parse_args()
    require(keccak(b"").hex() == "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470", "Ethereum Keccak empty-input vector")
    data = load_data()
    cases, registry = data["cases"], data["chain_registry"]
    require([c["id"] for c in cases] == ["polygon_to_rayls", "rayls_to_polygon"], "missing bridge direction")
    pairs = [reconcile(c, registry) for c in cases]
    require(len({p["guid"] for p in pairs}) == 2, "these must be distinct messages")
    controls = run_controls(*cases, registry)
    files = verify_manifest()
    if args.json:
        print(json.dumps({"case_results":pairs,"rejected_controls":controls,"verified_files":files}, indent=2))
    else:
        for row in pairs:
            print(f"PASS {row['case']}: {row['amount']} units; GUID {row['guid']}")
        print(f"PASS {len(controls)} altered observations rejected; {files} package hashes matched")
        print("Scope: saved explorer fields; publication does not depend on a live RPC.")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, OSError) as exc:
        sys.exit(f"FAIL: {exc}")
