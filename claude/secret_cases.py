"""Test data: each deny rule with something it must refuse."""

# (rule, example path); "~" stands for the home folder.
SECRET_FILES = [
    *[
        (f"//**/{name}", f"/work/app/{name}")
        for name in (
            ".env",
            ".envrc",
            ".env.local",
            ".env.development",
            ".env.dev",
            ".env.test",
            ".env.staging",
            ".env.production",
            ".env.prod",
        )
    ],
    ("//**/.env.*.local", "/work/.env.production.local"),
    ("//**/*.key", "/work/certs/server.key"),
    ("//**/*-key.pem", "/work/certs/server-key.pem"),
    ("//**/*_key.pem", "/work/certs/server_key.pem"),
    ("//**/*.private.pem", "/work/certs/server.private.pem"),
    ("//**/*.p12", "/work/certs/client.p12"),
    ("//**/*.pfx", "/work/certs/client.pfx"),
    *[
        (f"~/{name}", f"~/{name}")
        for name in (
            ".gradle/gradle.properties",
            ".m2/settings.xml",
            ".m2/settings-security.xml",
            ".pypirc",
            ".netrc",
            ".npmrc",
            ".git-credentials",
            ".docker/config.json",
            ".ssh/id_rsa",
            ".ssh/id_ed25519",
            ".ssh/id_ecdsa",
            ".ssh/id_ed25519_sk",
            ".ssh/id_ecdsa_sk",
            ".ssh/id_dsa",
            ".config/gh/hosts.yml",
            ".claude/.credentials.json",
        )
    ],
    ("~/.aws/**", "~/.aws/sso/cache/token.json"),
    ("~/.kube/**", "~/.kube/config"),
    ("~/.config/op/**", "~/.config/op/config"),
]

HARMLESS_FILES = [
    "/work/.env.example",
    "/work/.env.sample",
    "/work/.env.template",
    "/work/src/env.py",
    "/work/certs/cert.pem",
    "~/.ssh/config",
    "~/.ssh/id_ed25519.pub",
    "~/.claude/projects/work/memory/MEMORY.md",
]

# (rule, example command)
SECRET_COMMANDS = [
    ("op *", "op item get foo"),
    ("security find-generic-password *", "security find-generic-password -s foo -w"),
    ("security find-internet-password *", "security find-internet-password -s foo -w"),
    ("security dump-keychain *", "security dump-keychain"),
    ("security export *", "security export -k login.keychain"),
    ("gh auth token *", "gh auth token"),
    ("gh auth status *--show-token*", "gh auth status --show-token"),
    ("gh auth status -t*", "gh auth status -t"),
    ("gh auth status * -t*", "gh auth status --hostname github.com -t"),
    ("gh auth git-credential *", "gh auth git-credential get"),
    ("git credential fill *", "git credential fill"),
    ("git credential-osxkeychain get *", "git credential-osxkeychain get"),
    ("git config --get-all credential.*", "git config --get-all credential.helper"),
    ("gcloud auth print-access-token *", "gcloud auth print-access-token"),
    ("gcloud auth print-identity-token *", "gcloud auth print-identity-token"),
    (
        "gcloud auth application-default print-access-token *",
        "gcloud auth application-default print-access-token",
    ),
    ("aws configure export-credentials *", "aws configure export-credentials --profile x"),
    ("aws configure get *key*", "aws configure get aws_secret_access_key"),
    ("aws configure get *token*", "aws configure get aws_session_token"),
    ("kubectl get secret *", "kubectl get secret db -o yaml"),
    ("kubectl get secrets *", "kubectl get secrets -A"),
    ("kubectl get secret/*", "kubectl get secret/db -o yaml"),
]
