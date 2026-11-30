#!/usr/bin/env python3
"""Run FEAT-178 qualification without putting phone numbers, tokens or keys in evidence."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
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
    return 0 if status=="pass" else 3 if status=="platform_failure" else 1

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

def vertical():
    run=str(uuid.uuid4());env=os.environ.copy();env["FEAT178_QUALIFICATION_RUN_ID"]=run
    result=subprocess.run(["pnpm","tauri:login-local","--qualify"],cwd=DESKTOP,env=env)
    if result.returncode==2:return report("not_run","vertical",reason="operator_cancelled_sms_configuration")
    if result.returncode==3:return report("platform_failure","vertical",reason="signing_keychain_or_local_setup")
    if result.returncode:return report("not_run","vertical",reason="live_run_incomplete")
    rd=STATE/"qualification"/run
    try:
        proof=json.loads((rd/"binding.json").read_text())
        done=json.loads((rd/"normal-exit.json").read_text())
    except (OSError,ValueError):
        return report("harness_failure","vertical",reason="live_receipt_missing")
    expected=dict(run=run,route="/chat",fresh_sms=True,workspace=True,protected_storage=True,
                  balance_hundredths=3000,host_bound=True,native_turn_started=False)
    if proof!=expected or done.get("run")!=run or done.get("normal_exit") is not True or done.get("exit_code") not in (0,87):
        return report("harness_failure","vertical",reason="live_receipt_mismatch")
    return report("pass","vertical",run=run,live_sms=True,host_bound=True,normal_exit=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case",choices=CASES)
    parser.add_argument("--component",action="store_true",help="Run the named isolated component case only")
    parser.add_argument("--vertical",action="store_true",help="Open the signed client for user-assisted SMS verification")
    args=parser.parse_args()
    if args.vertical and not args.case and not args.component:return vertical()
    if args.case and args.component:return component(args.case)
    if args.case:return report("not_run","product",case=args.case,reason="awaiting_qualified_vertical_and_product_slices")
    parser.error("choose --vertical or --case, with --component for stand-alone checks")
if __name__=="__main__":sys.exit(main())
