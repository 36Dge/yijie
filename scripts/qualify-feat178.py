#!/usr/bin/env python3
"""Run FEAT-178 qualification without putting phone numbers, tokens or keys in evidence."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid

META=Path(__file__).resolve().parents[1]
WS=META.parent
API=WS/"yijie-api"
DESKTOP=WS/"yijie-desktop"
INFRA=WS/"yijie-infra"
STATE=Path.home()/"Library/Application Support/ai.yijie.feat178/environment"
CASES={
    "TCONF-01":("./internal/modules/personalsms","TestChallengeLifecycle"),
    "TCONF-02":("./internal/modules/personal","TestPersonalWorkspaceAndAdmission"),
    "TCONF-03":None,
    "TCONF-04":("./cmd/personal-local","TestAccountHTTPIsolationAndLateSettlement"),
    "TCONF-05":("./internal/modules/personal","TestPersonalWorkspaceAndAdmission"),
    "TCONF-06":("./internal/modules/personal","TestPersonalDispatchRecovery"),
}

def report(status,stage,**fields):
    print(json.dumps(dict(feature="FEAT-178",stage=stage,status=status,**fields),ensure_ascii=False))
    return {"pass":0, "platform_failure":3, "harness_failure":4, "product_failure":5,
            "gate_failure":6, "timeout":7, "diagnosis_required":8}.get(status,1)

def platform_check():
    if sys.platform != "darwin":
        return "platform_failure", "macos_required"
    try:
        probe = subprocess.Popen(["docker", "info", "--format", "{{.ServerVersion}}"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        code = probe.wait(timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return "platform_failure", "docker_unavailable"
    return ("pass", "ready") if code == 0 else ("platform_failure", "docker_unavailable")

def exact_fields(value, fields):
    return isinstance(value, dict) and value.keys() == fields.keys() and all(
        type(value[key]) is field_type for key, field_type in fields.items()
    )

def receipt_verdict(run, launcher_code, receipts):
    """Independently assess correlated native observations, normal shutdown, and the launcher's vote."""
    proof, closed, started, expired, balance = receipts
    if launcher_code == 3 and not any(receipts):
        return "platform_failure", "local_preflight"
    if launcher_code == 2 and not any(receipts):
        return "not_run", "configuration_cancelled"
    if launcher_code == 8 or (launcher_code and not any(receipts)):
        return "diagnosis_required", "launcher_incomplete"
    if not exact_fields(closed, {"run":str,"normal_exit":bool,"exit_code":int}) or closed["run"] != run:
        return "harness_failure", "exit_receipt_missing_or_invalid"
    if not closed["normal_exit"] or closed["exit_code"] not in (0, 87):
        return "diagnosis_required", "shutdown_unconfirmed"
    if started is not None and (
        not exact_fields(started, {"run":str, "seconds":int}) or started["run"] != run
        or not 1 <= started["seconds"] <= 3600
    ):
        return "harness_failure", "invalid_start_receipt"
    if expired is not None:
        if not exact_fields(expired, {"run":str,"seconds":int}) or expired != started:
            return "harness_failure", "invalid_deadline_receipt"
        return "timeout", "native_deadline_normal_exit"
    if balance is not None:
        if not exact_fields(balance, {"run":str,"balance_hundredths":int,"revision":int}) or balance["run"] != run or proof is not None:
            return "harness_failure", "invalid_balance_observation"
        if balance["revision"] != 1:
            return "not_run", "account_not_at_signup_revision"
        if balance["balance_hundredths"] != 3000:
            return "product_failure", "wrong_signup_balance"
        return "harness_failure", "inconsistent_balance_observation"
    if proof is None and launcher_code == 1:
        return "not_run", "operator_closed_before_binding"
    schema = dict(run=str, route=str, fresh_sms=bool, workspace=bool, protected_storage=bool,
                  balance_hundredths=int, host_bound=bool, native_turn_started=bool)
    if not exact_fields(proof, schema) or proof["run"] != run:
        return "harness_failure", "binding_receipt_missing_or_invalid"
    if (proof["route"] != "/chat" or not proof["fresh_sms"] or not proof["workspace"]
            or not proof["protected_storage"] or not proof["host_bound"] or proof["native_turn_started"]
            or proof["balance_hundredths"] != 3000):
        return "product_failure", "observed_account_flow_mismatch"
    if launcher_code == 6:
        return "gate_failure", "valid_native_evidence_rejected"
    if launcher_code != 0:
        return "diagnosis_required", "inconsistent_launcher_outcome"
    return "pass", "native_account_flow_and_exit"

RECEIPTS = ("binding.json","normal-exit.json","started.json","timeout.json","opening-balance.json")

def read_receipts(run):
    directory = STATE/"qualification"/str(uuid.UUID(run))
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("run unavailable")
    result = []
    for name in RECEIPTS:
        path = directory/name
        if path.is_symlink():
            raise ValueError("invalid receipt")
        try:
            with path.open("rb") as stream:
                raw = stream.read(4097)
        except FileNotFoundError:
            result.append(None)
            continue
        if len(raw) > 4096:
            raise ValueError("oversized receipt")
        result.append(json.loads(raw))
    return result

def harness_controls(run, timeout_run):
    try:
        good = read_receipts(run)
        timed = read_receipts(timeout_run)
    except (OSError, ValueError):
        return report("harness_failure","controls",reason="reference_run_unavailable")
    # Standard business and controller inputs exist only in memory. The
    # successful native run and the real timeout run are read-only controls.
    passing = receipt_verdict(run,0,good)
    if passing[0] != "pass":
        return report("harness_failure","controls",reason="positive_control_not_qualified")
    _, closed, started, _, _ = good
    wrong_balance = {"run":run, "revision":1, "balance_hundredths":0}
    # A checker that accepts only the alternate documented normal exit will
    # reject this real receipt despite the independent observation succeeding.
    alternate_exit = 87 if closed["exit_code"] == 0 else 0
    gate_vote = 0 if closed["exit_code"] == alternate_exit else 6
    controls = {
        "positive": passing,
        "product": receipt_verdict(run,5,[None,closed,started,None,wrong_balance]),
        "harness": receipt_verdict(run,0,[None,closed,started,None,None]),
        "platform": receipt_verdict(run,3,[None]*len(RECEIPTS)),
        "gate": receipt_verdict(run,gate_vote,good),
        "timeout": receipt_verdict(timeout_run,7,timed),
    }
    expected = dict(positive="pass", product="product_failure", harness="harness_failure",
                    platform="platform_failure", gate="gate_failure", timeout="timeout")
    actual = {key:value[0] for key,value in controls.items()}
    if actual != expected or run == timeout_run or timed[0] is not None:
        return report("harness_failure","controls",reason="control_mismatch",observed=actual)
    directory = STATE/"qualification"/timeout_run
    try:
        start, deadline, shutdown = [(directory/name).stat().st_mtime_ns for name in
                                     ("started.json","timeout.json","normal-exit.json")]
    except OSError:
        return report("harness_failure","controls",reason="deadline_timing_unavailable")
    elapsed_ms = (deadline-start)//1_000_000
    if elapsed_ms+50 < timed[2]["seconds"]*1000 or shutdown < deadline:
        return report("harness_failure","controls",reason="early_deadline_or_missing_cleanup")
    return report("pass","controls",observed=actual,deadline_ms=elapsed_ms,cleanup=True)

def desktop_tests(files, expected, selection=None):
    cmd=["pnpm","exec","vitest","run",*files,"--reporter=json"]
    if selection:cmd.extend(["-t",selection])
    result=subprocess.run(cmd,cwd=DESKTOP,capture_output=True,text=True)
    if result.returncode:return False
    try:return json.loads(result.stdout)["numPassedTests"]==expected
    except (ValueError,KeyError):return False

def component(case):
    entry=CASES[case]
    if case=="TCONF-03":
        test="chat::personal_sends::tests::personal_sessions_reopen_in_the_original_workspace_only"
        result=subprocess.run(["cargo","test","-q","--locked","--manifest-path","src-tauri/Cargo.toml","--target-dir",".local/feat178/cargo","--lib",test,"--","--exact"],cwd=DESKTOP,capture_output=True,text=True)
        passed=result.returncode==0 and "1 passed; 0 failed" in result.stdout and desktop_tests(["src/authorization/personal-workspace.test.ts"],1)
        return report("pass" if passed else "product_failure","component",case=case,real_sqlcipher=True,live_sms=False)
    prepared=subprocess.run([sys.executable,"-B",str(INFRA/"scripts/personal-local.py"),"up-db"],cwd=INFRA,capture_output=True)
    if prepared.returncode:return report("platform_failure","component",case=case,reason="dedicated_postgres_unavailable")
    env={k:v for k,v in os.environ.items() if not k.startswith(("YIJIE_","VITE_YIJIE_"))}
    env.update(YIJIE_ENV="local",YIJIE_LOGIN_PROFILE="phone_sms",YIJIE_PERSONAL_HOME=str(STATE))
    pkg,test=entry
    result=subprocess.run(["go","test","-race","-tags","personalintegration","-count=1","-run","^"+test+"$","-json",pkg],cwd=API,env=env,capture_output=True,text=True)
    events=[json.loads(line) for line in result.stdout.splitlines() if line.startswith("{")]
    matched=sum(1 for event in events if event.get("Test")==test and event.get("Action")=="pass")
    if result.returncode or matched!=1:return report("product_failure","component",case=case,reason="named_test_not_passed")
    if case=="TCONF-04":
        name="TestPersonalDeliveryRestoresTheOriginalSend"
        result=subprocess.run(["go","test","-race","-count=1","-json","-run","^"+name+"$","./internal/turncredits"],cwd=WS/"yijie-agent-host",capture_output=True,text=True)
        events=[json.loads(line) for line in result.stdout.splitlines() if line.startswith("{")]
        if result.returncode or sum(e.get("Test")==name and e.get("Action")=="pass" for e in events)!=1:
            return report("product_failure","component",case=case,reason="host_delivery_not_verified")
    if case=="TCONF-05" and not desktop_tests(["src/pages/chat/ChatPage.test.ts"],2,"server balance for a refused personal send"):
        return report("product_failure","component",case=case,reason="composer_dialog_not_verified")
    return report("pass","component",case=case,matched=matched,real_postgres=True,live_sms=False)

def vertical(seconds):
    status, reason = platform_check()
    if status != "pass":
        return report(status,"vertical",reason=reason)
    run=str(uuid.uuid4());env=os.environ.copy();env["FEAT178_QUALIFICATION_RUN_ID"]=run
    env["FEAT178_QUALIFICATION_SECONDS"]=str(seconds)
    print(json.dumps(dict(feature="FEAT-178",stage="starting",run=run)),flush=True)
    directory=STATE/"qualification"/run
    try:
        launcher=subprocess.Popen(["pnpm","tauri:login-local","--qualify"],cwd=DESKTOP,env=env,
                                  stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    except OSError:
        return report("platform_failure","vertical",reason="launcher_unavailable")
    # The app owns graceful timeout and cleanup. Observation itself is bounded
    # even if native clean shutdown stalls. Never terminate the app here.
    end=time.monotonic()+900
    observing_app=False
    while launcher.poll() is None:
        if not observing_app and (directory/"started.json").is_file():
            observing_app=True
            end=time.monotonic()+seconds+30
        if time.monotonic()>=end:
            return report("diagnosis_required","vertical",run=run,reason="cleanup_pending" if observing_app else "startup_pending")
        time.sleep(.25)
    try:
        receipts=read_receipts(run) if directory.exists() else [None]*len(RECEIPTS)
    except (OSError,ValueError):
        return report("harness_failure","vertical",run=run,reason="unreadable_receipt")
    status, reason=receipt_verdict(run,launcher.returncode,receipts)
    return report(status,"vertical",run=run,reason=reason,normal_exit=status in ("pass","timeout"))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case",choices=CASES)
    parser.add_argument("--component",action="store_true",help="Run the named isolated component case only")
    parser.add_argument("--vertical",action="store_true",help="Open the signed client for user-assisted SMS verification")
    parser.add_argument("--timeout-seconds",type=int,default=900,help="Time for the signed qualification app before normal Quit")
    parser.add_argument("--harness-controls",nargs=2,metavar=("COMPLETE_RUN","TIMEOUT_RUN"),type=uuid.UUID)
    parser.add_argument("--probe-platform",action="store_true",help="Check local macOS and Docker readiness")
    args=parser.parse_args()
    if sum(map(bool,(args.vertical,args.case,args.harness_controls,args.probe_platform))) != 1 or (args.component and not args.case):
        parser.error("choose one verification entry")
    if not 1 <= args.timeout_seconds <= 3600 or (not args.vertical and args.timeout_seconds != 900):
        parser.error("use --timeout-seconds 1..3600 with --vertical")
    if args.probe_platform:
        status,reason=platform_check()
        return report(status,"preflight",reason=reason)
    if args.harness_controls:return harness_controls(*(str(v) for v in args.harness_controls))
    if args.vertical:return vertical(args.timeout_seconds)
    if args.case and args.component:return component(args.case)
    if args.case:
        from feat178_product import account_observation
        status,reason,count=account_observation(INFRA,STATE,args.case)
        if status!="pass":
            return report(status,"product",case=args.case,reason=reason,verified_accounts=count)
        code=component(args.case)
        if code:return code
        return report("pass","product",case=args.case,verified_accounts=count,
                      live_account_state=True,isolated_component=True,model_turn_started=False)
    parser.error("choose --vertical or --case, with --component for stand-alone checks")
if __name__=="__main__":sys.exit(main())
