#!/usr/bin/env sh
# Run a single web instance with the job runner on the same persistent disk.
set -eu
export ERP_DEMO_MODE=0
: "${SECRET_KEY:?Set a unique production secret}"
: "${DATABASE_PATH:?Set an absolute persistent database path}"
: "${UPLOAD_DIR:?Set an absolute persistent attachment path}"
: "${AUTO_BACKUP_DIR:?Set a persistent backup directory}"
export UMASK=077
umask 077
# Initialize schema before starting both processes.
python -c 'import app'
python -m flask --app app run-jobs --loop &
jobs_pid=$!
gunicorn --workers 1 --threads 4 --bind "0.0.0.0:${PORT:-5000}" app:app &
web_pid=$!
cleanup() { kill "$jobs_pid" "$web_pid" 2>/dev/null || true; }
trap cleanup INT TERM EXIT
# Restart service if either process stops.
while kill -0 "$web_pid" 2>/dev/null && kill -0 "$jobs_pid" 2>/dev/null; do sleep 5; done
exit 1
