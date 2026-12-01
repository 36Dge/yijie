#!/usr/bin/env python3
"""Verify FEAT-179 local observations. Print only closed verdicts and aggregate controls."""
import argparse
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import uuid


ROOT = Path(__file__).resolve().parents[2]
API = ROOT / "yijie-api"
spec = importlib.util.spec_from_file_location("ledger_inventory", ROOT / "yijie-infra/scripts/account-migration-inventory.py")
inventory = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inventory)
STATE = inventory.ACCOUNT
CODES = dict(passed=0, platform_failure=3, harness_failure=4, product_failure=5, gate_failure=6, timeout=7)
CONTROL_FIELDS = set("""schema_version source_revision source_net initial staged staged_visible_rows published
replayed published_revision replay_revision imported_rows archived_sum other_balance other_imported_rows
conversation_sends transfer_postings schema_released""".split())
OBSERVATION = dict(route=str, user_id=str, tenant_id=str, balance_hundredths=int, revision=int, imported_rows=int)


class EvidenceError(Exception):
    pass


def platform(host):
    return "passed" if host == "darwin" else "platform_failure"


def control_verdict(value, preview, published, vote=0):
    if not isinstance(value, dict) or set(value) != CONTROL_FIELDS or type(value["schema_released"]) is not bool:
        return "harness_failure"
    if any(type(value[k]) is not int for k in CONTROL_FIELDS - {"schema_released"}):
        return "harness_failure"
    if not (value["schema_version"] == 1 and value["schema_released"]):
        return "harness_failure"
    if not (value["initial"] == value["staged"] == value["other_balance"] == 3000
            and value["staged_visible_rows"] == value["other_imported_rows"] == value["conversation_sends"] == 0
            and value["published_revision"] == value["replay_revision"] == 2 and value["transfer_postings"] == 1
            and value["imported_rows"] == value["source_revision"] == preview["source_revision"]
            and value["source_net"] == value["archived_sum"] == preview["source_balance_hundredths"]
            and published == value["replayed"] == value["initial"] + value["source_net"]):
        return "product_failure"
    return "passed" if vote == 0 else "gate_failure"


class Receipts:
    def __init__(self, run, collection="qualification"):
        self.run = str(run)
        self.dir = STATE / collection / self.run
        info = self.dir.stat()
        if self.dir.resolve(strict=True) != self.dir or not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise EvidenceError

    def read(self, name, **fields):
        path = self.dir / (name + ".json")
        info = path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid()
                or info.st_mode & 0o077 or not 0 < info.st_size <= 4096):
            raise EvidenceError
        data = json.loads(path.read_bytes())
        fields["run"] = str
        if data.keys() != fields.keys() or any(type(data[k]) is not field for k, field in fields.items()) or data["run"] != self.run:
            raise EvidenceError
        return data

    def time(self, name):
        return (self.dir / (name + ".json")).stat().st_mtime_ns

    def released(self):
        return (self.read("ledger-cleanup", schema_released=bool)["schema_released"]
                and self.read("ledger-keys-released", released=bool)["released"]
                and all(not (self.dir / name).exists() for name in ("native", "host-identities")))

    def verify_exit(self):
        closed = self.read("normal-exit", normal_exit=bool, exit_code=int)
        if not closed["normal_exit"] or closed["exit_code"] not in (0, 87) or not self.released():
            raise EvidenceError
        return self.read("ledger-verdict", launcher_code=int)["launcher_code"]


def timeout_check(run):
    receipts = Receipts(run)
    vote = receipts.verify_exit()
    timed = receipts.read("timeout", seconds=int)
    elapsed_ms = (receipts.time("timeout") - receipts.time("started")) // 1_000_000
    if (timed != receipts.read("started", seconds=int) or not 1 <= timed["seconds"] <= 3600
            or elapsed_ms + 50 < timed["seconds"] * 1000 or receipts.time("normal-exit") < receipts.time("timeout")
            or (receipts.dir / "ledger-initial.json").exists()):
        raise EvidenceError
    return ("timeout" if vote == 7 else "gate_failure"), elapsed_ms


def check_controls(run, login, decision):
    timed, elapsed = timeout_check(run)
    before = inventory.preview_transfer(login, decision)
    env = dict(os.environ, YIJIE_ENV="local", YIJIE_LOGIN_PROFILE="phone_sms", YIJIE_PERSONAL_HOME=str(STATE))
    command = ["go", "run", "-trimpath", "./cmd/personal-local", "rehearse-ledger"]
    result = subprocess.run(command, cwd=API, env=env, capture_output=True, text=True)
    if result.returncode:
        raise EvidenceError
    value = json.loads(result.stdout)
    if inventory.preview_transfer(login, decision) != before:
        return "product_failure", {}
    # The two balances belong to different real scratch accounts. Only the pure
    # evaluator receives the negative control inputs. No receipts or databases are edited.
    actual = dict(
        positive=control_verdict(value, before, value["published"]),
        product=control_verdict(value, before, value["other_balance"]),
        harness=control_verdict(None, before, value["published"]),
        platform=platform("unsupported"),
        gate=control_verdict(value, before, value["published"], vote=6),
        timeout=timed,
    )
    expected = dict(positive="passed", product="product_failure", harness="harness_failure",
                    platform="platform_failure", gate="gate_failure", timeout="timeout")
    return ("passed" if expected == actual else "harness_failure"), dict(controls=actual, deadline_ms=elapsed)


def sms_verified(receipts, login, decision):
    # Match the real challenge to the operator-approved historical recipient in
    # the live identity store. Return counts only, never a phone key or subject.
    original = Receipts(login).read("account-login", route=str, user_id=str, tenant_id=str, revision=int, balance_hundredths=int)
    def timestamp(name):
        return datetime.fromtimestamp(receipts.time(name) / 1e9, timezone.utc).isoformat()
    sql = """SELECT json_build_object('verified',count(*)) FROM personal_sms_challenges c
        JOIN personal_sms_recipient_grant_history g ON g.phone_key=c.phone_key AND g.id=:'proof'::uuid AND g.units>0
        JOIN personal_phone_subjects s ON s.phone_key=c.phone_key
        JOIN user_identities i ON i.subject=s.subject::text AND i.user_id=:'owner'::uuid AND i.issuer='https://localhost:18443/realms/yijie-178'
        WHERE c.phase='consumed' AND c.issued_at BETWEEN :'start'::timestamptz AND :'finish'::timestamptz;"""
    observed = inventory.snapshot(STATE / "api-dsn", "yijie_personal", 19432, "yijie_personal_178", sql,
                                  dict(owner=uuid.UUID(original["user_id"]), proof=decision,
                                       start=timestamp("started"), finish=timestamp("ledger-initial")))
    return observed == {"verified": 1}


def native_verdict(run, login, decision):
    receipts = Receipts(run)
    vote = receipts.verify_exit()
    receipts.read("started", seconds=int)
    if (receipts.dir / "timeout.json").exists():
        return timeout_check(run)[0]
    if (receipts.dir / "ledger-error.json").exists():
        return "product_failure" if vote == 5 else "gate_failure"
    first = receipts.read("ledger-initial", **OBSERVATION)
    stage = receipts.read("ledger-stage-read", **OBSERVATION)
    staged = receipts.read("ledger-staged", source_revision=int)
    published = receipts.read("ledger-published", source_net=int, source_revision=int, target_before=int,
                              published_revision=int, replayed_revision=int, transfer_postings=int, conversation_sends=int)
    final = receipts.read("ledger-readback", route=str, balance_hundredths=int, revision=int, imported_first_page=int, latest_posting=str)
    rendered = receipts.read("ledger-rendered", visible_transfer=bool)
    real = inventory.preview_transfer(login, decision)
    order = ["started", "ledger-initial", "ledger-staged", "ledger-stage-read", "ledger-published",
             "ledger-readback", "ledger-rendered", "normal-exit", "ledger-verdict"]
    if any(receipts.time(a) > receipts.time(b) for a, b in zip(order, order[1:])):
        raise EvidenceError
    valid = (first == stage and first["route"] == final["route"] == "/chat"
             and uuid.UUID(first["user_id"]).int and uuid.UUID(first["tenant_id"]).int
             and first["imported_rows"] == 0 and first["balance_hundredths"] == published["target_before"] == 3000
             and first["revision"] == 1 and published["transfer_postings"] == 1 and published["conversation_sends"] == 0
             and staged["source_revision"] == published["source_revision"] == real["source_revision"]
             and published["source_net"] == real["source_balance_hundredths"]
             and final["revision"] == published["published_revision"] == published["replayed_revision"] == 2
             and final["balance_hundredths"] == first["balance_hundredths"] + published["source_net"]
             and final["latest_posting"] == "migration_transfer" and final["imported_first_page"] == min(20, real["source_revision"])
             and rendered["visible_transfer"] and sms_verified(receipts, login, decision))
    if not valid:
        return "product_failure"
    return "passed" if vote == 0 else "gate_failure"


def signed_preview(run, session, login, decision):
    plan = Receipts(run, "migrations")
    sms = Receipts(session)
    dispatch = sms.read("ledger-sms-reservation", intent=str)
    shown = plan.read("signed-preview-ui", displayed=int, maintenance=bool, pid=int, tenant=str, user=str)
    api = plan.read("signed-preview-api", **dict.fromkeys(
        "source_net source_revision opening staged_rows published published_revision replay_revision imported_first_page transfers sends other_rows actual_balance actual_revision".split(), int),
        head=str, released=bool)
    original = Receipts(login).read("account-login", route=str, user_id=str, tenant_id=str, balance_hundredths=int, revision=int)
    before = inventory.preview_transfer(login, decision)
    if not sms.time("ledger-sms-reservation") <= plan.time("signed-preview-api") <= plan.time("signed-preview-ui"):
        raise EvidenceError
    query = """SELECT json_build_object('verified',count(*)) FROM personal_sms_challenges c
        JOIN personal_sms_recipient_grant_history g ON g.phone_key=c.phone_key AND g.id=:'decision'::uuid AND g.units>0
        JOIN personal_phone_subjects s ON s.phone_key=c.phone_key
        JOIN user_identities i ON i.subject=s.subject::text AND i.user_id=:'owner'::uuid
            AND i.issuer='https://localhost:18443/realms/yijie-178'
        WHERE c.intent_id=:'intent'::uuid AND c.phase='consumed';"""
    observed = inventory.snapshot(STATE / "api-dsn", "yijie_personal", 19432, "yijie_personal_178", query,
                                 dict(decision=decision, intent=uuid.UUID(dispatch["intent"]), owner=uuid.UUID(original["user_id"])))
    valid = (observed == {"verified": 1} and shown["maintenance"] and shown["pid"] > 1
             and (shown["user"], shown["tenant"]) == (original["user_id"], original["tenant_id"])
             and api["opening"] == api["actual_balance"] == original["balance_hundredths"] and api["actual_revision"] == original["revision"]
             and api["staged_rows"] == api["sends"] == api["other_rows"] == 0 and api["transfers"] == 1
             and api["published_revision"] == api["replay_revision"] == api["actual_revision"] + 1
             and api["head"] == "migration_transfer" and api["imported_first_page"] == min(20, api["source_revision"])
             and api["source_revision"] == before["source_revision"] and api["source_net"] == before["source_balance_hundredths"]
             and api["published"] == api["opening"] + api["source_net"] == shown["displayed"] and api["released"])
    return "passed" if valid else "product_failure"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--controls", type=uuid.UUID, metavar="TIMEOUT_RUN")
    actions.add_argument("--native-run", type=uuid.UUID)
    actions.add_argument("--signed-preview", type=uuid.UUID)
    parser.add_argument("--session-run", type=uuid.UUID)
    parser.add_argument("--receiver-login", required=True, type=uuid.UUID)
    parser.add_argument("--recipient-proof", required=True, type=uuid.UUID)
    args = parser.parse_args()
    if bool(args.signed_preview) != bool(args.session_run):
        parser.error("--signed-preview and --session-run must be supplied together")
    status = platform(sys.platform)
    details = {}
    if status == "passed":
        try:
            if args.controls:
                status, details = check_controls(args.controls, args.receiver_login, args.recipient_proof)
            elif args.signed_preview:
                status = signed_preview(args.signed_preview, args.session_run, args.receiver_login, args.recipient_proof)
            else:
                status = native_verdict(args.native_run, args.receiver_login, args.recipient_proof)
        except inventory.InventoryError:
            status = "platform_failure"
        except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError, EvidenceError):
            status = "harness_failure"
    print(json.dumps(dict(feature="FEAT-179", stage="controls" if args.controls else "vertical", status=status, **details)))
    return CODES[status]


if __name__ == "__main__":
    sys.exit(main())
