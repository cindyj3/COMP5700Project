# COMP 5700 - Final Project

import pandas as pd
from pathlib import Path
import re

# Paths / Config

# Base directory
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUT_DIR = BASE_DIR / "output"

OUT_DIR.mkdir(exist_ok=True)

PULL_PATH = DATA_DIR / "all_pull_request.parquet"
REPO_PATH = DATA_DIR / "all_repository.parquet"
TASK_TYPE_PATH = DATA_DIR / "pr_task_type.parquet"
COMMIT_PATH = DATA_DIR / "pr_commit_details.parquet"

# Helpers

def clean_patch(patch: str) -> str:
    """
    Clean the 'patch' text to remove problematic / non-ASCII characters
    that might cause encoding issues when saving to CSV.
    Keeps tabs and newlines and normal printable characters.
    """
    if pd.isna(patch):
        return ""
    # keep ASCII whitespace + printable: \t \n \r and space–~
    return re.sub(r"[^\x09\x0A\x0D\x20-\x7E]", "", str(patch))


# Security keywords list for Task 5.

SECURITY_TERMS = [
    "race", "racy", "buffer", "overflow", "stack", "integer", "signedness",
    "underflow", "improper", "unauthenticated", "gain access", "permission",
    "cross site", "css", "xss", "denial service", "dos", "crash", "deadlock",
    "injection", "request forgery", "csrf", "xsrf", "forged", "security",
    "vulnerability", "vulnerable", "exploit", "attack", "bypass", "backdoor",
    "threat", "expose", "breach", "violate", "fatal", "blacklist", "overrun",
    "insecure",
]


# Build a single regex pattern for efficiency
SEC_PATTERN = re.compile(
    "|".join(re.escape(term) for term in SECURITY_TERMS),
    flags=re.IGNORECASE,
)

def is_security_related(title: str, body: str) -> int:
    """
    Returns 1 if any security term appears in the PR title or body,
    else returns 0.
    """
    text = f"{title or ''} {body or ''}"
    return 1 if SEC_PATTERN.search(text) else 0


# Load tables

print("Loading Parquet tables from 'data/'...")

df_pull = pd.read_parquet(PULL_PATH)        # all_pull_request
df_repo = pd.read_parquet(REPO_PATH)        # all_repository
df_task = pd.read_parquet(TASK_TYPE_PATH)   # pr_task_type
df_commit = pd.read_parquet(COMMIT_PATH)    # pr_commit_details

print("  all_pull_request:", df_pull.shape)
print("  all_repository :", df_repo.shape)
print("  pr_task_type   :", df_task.shape)
print("  pr_commit_details:", df_commit.shape)

# Task 1
# From all_pull_request:
# TITLE, ID, AGENTNAME, BODYSTRING, REPOID, REPOURL

print("\n=== TASK 1: building pull request CSV ===")
task1 = df_pull[["title", "id", "agent", "body", "repo_id", "repo_url"]].rename(
    columns={
        "title": "TITLE",
        "id": "ID",
        "agent": "AGENTNAME",
        "body": "BODYSTRING",
        "repo_id": "REPOID",
        "repo_url": "REPOURL",
    }
)

task1_path = OUT_DIR / "task1_all_pull_request.csv"
task1.to_csv(task1_path, index=False)
print(f"Saved: {task1_path}")

# Task 2
# From all_repository:
# REPOID, LANG, STARS, REPOURL

print("\n=== TASK 2: building repository CSV ===")
task2 = df_repo[["id", "language", "stars", "url"]].rename(
    columns={
        "id": "REPOID",
        "language": "LANG",
        "stars": "STARS",    # if your column is 'stargazers_count', swap it here
        "url": "REPOURL",
    }
)

task2_path = OUT_DIR / "task2_all_repository.csv"
task2.to_csv(task2_path, index=False)
print(f"Saved: {task2_path}")

# Task 3
# From pr_task_type:
# PRID, PRTITLE, PRREASON, PRTYPE, CONFIDENCE

print("\n=== TASK 3: building PR task type CSV ===")
task3 = df_task[["id", "title", "reason", "type", "confidence"]].rename(
    columns={
        "id": "PRID",
        "title": "PRTITLE",
        "reason": "PRREASON",
        "type": "PRTYPE",
        "confidence": "CONFIDENCE",
    }
)

task3_path = OUT_DIR / "task3_pr_task_type.csv"
task3.to_csv(task3_path, index=False)
print(f"Saved: {task3_path}")

# Task 4
# From pr_commit_details:
# PRID, PRSHA, PRCOMMITMESSAGE, PRFILE, PRSTATUS,
# PRADDS, PRDELSS, PRCHANGECOUNT, PRDIFF (cleaned patch)

print("\n=== TASK 4: building commit details CSV ===")

print("Cleaning patch text...")
df_commit["patch_clean"] = df_commit["patch"].apply(clean_patch)

task4 = df_commit[
    ["pr_id", "sha", "message", "filename", "status",
     "additions", "deletions", "changes", "patch_clean"]
].rename(
    columns={
        "pr_id": "PRID",
        "sha": "PRSHA",
        "message": "PRCOMMITMESSAGE",
        "filename": "PRFILE",
        "status": "PRSTATUS",
        "additions": "PRADDS",
        "deletions": "PRDELSS",
        "changes": "PRCHANGECOUNT",
        "patch_clean": "PRDIFF",
    }
)

task4_path = OUT_DIR / "task4_pr_commit_details.csv"
task4.to_csv(task4_path, index=False)
print(f"Saved: {task4_path}")

# Task 5
# From outputs above, create CSV:
# ID, AGENT, TYPE, CONFIDENCE, SECURITY

print("\n=== TASK 5: building security summary CSV ===")

# Use Task 1 + Task 3 info
# task1 has: ID, AGENTNAME, TITLE, BODYSTRING
# task3 has: PRID, PRTYPE, CONFIDENCE

pull_small = task1[["ID", "AGENTNAME", "TITLE", "BODYSTRING"]]
task_small = task3[["PRID", "PRTYPE", "CONFIDENCE"]]

merged = pull_small.merge(task_small, left_on="ID", right_on="PRID", how="inner")

print("Rows after merge:", merged.shape[0])

# Compute SECURITY flag
merged["SECURITY"] = merged.apply(
    lambda row: is_security_related(row["TITLE"], row["BODYSTRING"]),
    axis=1,
)

task5 = merged.rename(
    columns={
        "AGENTNAME": "AGENT",
        "PRTYPE": "TYPE",
    }
)[["ID", "AGENT", "TYPE", "CONFIDENCE", "SECURITY"]]

task5_path = OUT_DIR / "task5_pr_security_summary.csv"
task5.to_csv(task5_path, index=False)
print(f"Saved: {task5_path}")

print("\nAll tasks (1–5) completed successfully.")
