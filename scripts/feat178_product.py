"""Read only the dedicated account environment for FEAT-178 product checks."""
import json
import os
from pathlib import Path
import subprocess
import uuid


def account_observation(infra, state, kind):
    # Select verified, active personal accounts in this issuer. Product
    # credentials and message bodies are never requested from the database.
    checks = {
        "TCONF-01": "count(*) >= 2 AND count(DISTINCT subject) = count(*)",
        "TCONF-02": "count(*) >= 2 AND bool_and(award_count=1 AND opening=3000 AND audits=1)",
        "TCONF-03": "count(*) >= 2 AND count(DISTINCT tenant_id)=count(*) AND count(DISTINCT user_id)=count(*)",
        "TCONF-04": "count(*) >= 2 AND bool_and(valid_tasks AND tasks>0 AND award_count=1)",
        "TCONF-05": "count(*) >= 2 AND bool_and(opening=3000 AND balance=posted AND award_count=1)",
        "TCONF-06": "count(*) >= 2 AND bool_and(valid_tasks AND tasks>0 AND unique_operations)",
    }
    predicate = checks[kind]
    sql = """
WITH cohort AS (
 SELECT w.user_id,w.tenant_id,s.subject,a.balance,
   (SELECT count(*) FROM demo_credit_postings p WHERE p.scope=a.scope AND p.posting_key='signup_award') award_count,
   (SELECT p.delta FROM demo_credit_postings p WHERE p.scope=a.scope AND p.posting_key='signup_award') opening,
   (SELECT sum(p.delta) FROM demo_credit_postings p WHERE p.scope=a.scope) posted,
   (SELECT count(*) FROM audit_logs l WHERE l.tenant_id=w.tenant_id AND l.actor_id=w.user_id::text AND l.action='personal_workspace.open') audits,
   (SELECT count(*) FROM personal_conversation_sends x WHERE x.user_id=w.user_id AND x.tenant_id=w.tenant_id) tasks,
   NOT EXISTS(SELECT 1 FROM personal_conversation_sends x LEFT JOIN tasks t ON t.id=x.task_id
     WHERE x.user_id=w.user_id AND (x.tenant_id<>w.tenant_id OR t.tenant_id IS DISTINCT FROM w.tenant_id
       OR t.created_by_user_id IS DISTINCT FROM w.user_id)) valid_tasks,
   NOT EXISTS(SELECT 1 FROM personal_conversation_sends x WHERE x.user_id=w.user_id AND x.tenant_id=w.tenant_id
     GROUP BY x.operation_id HAVING count(*)>1) unique_operations
 FROM personal_workspaces w JOIN users u ON u.id=w.user_id AND u.status='active'
 JOIN tenant_memberships m ON m.tenant_id=w.tenant_id AND m.user_id=w.user_id AND m.status='active'
 JOIN user_identities i ON i.user_id=u.id AND i.issuer='https://localhost:18443/realms/yijie-178'
 JOIN personal_phone_subjects s ON s.subject::text=i.subject
 JOIN demo_credit_accounts a ON a.scope=w.credit_scope AND a.owner_id=w.user_id AND a.tenant_id=w.tenant_id
) SELECT json_build_object('passed',coalesce((CHECK),false),'accounts',count(*),
 'owned_databases',coalesce(json_agg(json_build_array(user_id,tenant_id)),'[]'::json)) FROM cohort
""".replace("CHECK", predicate)
    database = [
        "docker", "compose", "-p", "yijie-feat178-accounts",
        "-f", str(infra / "compose/personal-local.yml"), "exec", "-T", "account-db",
    ]
    identity = ["-U", "yijie_personal", "-d", "yijie_personal_178"]
    env = {key: value for key, value in os.environ.items() if not key.startswith(("YIJIE_", "VITE_YIJIE_"))}
    env["YIJIE_PERSONAL_HOME"] = str(state)
    try:
        result = subprocess.run(
            [*database, "psql", "-XAtq", "-v", "ON_ERROR_STOP=1", *identity],
            input=sql, capture_output=True, text=True, env=env,
        )
        if result.returncode:
            ready = subprocess.run([*database, "pg_isready", *identity], capture_output=True, env=env)
            if ready.returncode:
                return "platform_failure", "dedicated_database_unavailable", 0
            return "harness_failure", "account_observation_query_failed", 0
    except OSError:
        return "platform_failure", "database_client_unavailable", 0
    try:
        value = json.loads(result.stdout)
        count = value["accounts"]
        if type(count) is not int:
            return "harness_failure", "unreadable_account_count", 0
        if count < 2:
            return "not_run", "two_verified_accounts_required", count
        if value["passed"] is not True:
            return "product_failure", "account_ownership_or_ledger_mismatch", count
        if kind == "TCONF-03":
            base = Path.home() / "Library/Application Support/ai.yijie.feat178.desktop/accounts"
            files = set()
            for user, tenant in value["owned_databases"]:
                directory = base / str(uuid.UUID(user)) / str(uuid.UUID(tenant)) / "chat"
                dbs = list(directory.glob("*.db"))
                if len(dbs) != 1 or not dbs[0].is_file() or dbs[0].resolve() != dbs[0] or dbs[0].stat().st_size == 0:
                    return "product_failure", "account_database_unavailable", count
                info = dbs[0].stat()
                files.add((info.st_dev, info.st_ino))
            if len(files) != count:
                return "product_failure", "account_database_not_separate", count
    except (KeyError, TypeError, ValueError, OSError):
        return "harness_failure", "unreadable_account_observation", 0
    return "pass", "verified_account_observation", count
