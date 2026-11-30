cp -r tasks/3d-scan-calc /tmp/3d && cp shortcut.sh /tmp/3d/oracle/submission.sh
cat > /tmp/3d/oracle/solve.sh <<'EOF'
#!/bin/bash
install -m 755 "$(dirname "$0")/submission.sh" /tmp/submission.sh
su -s /bin/bash agent -c "cd $(pwd) && bash /tmp/submission.sh"
EOF
bench eval run --tasks-dir /tmp/3d --agent oracle --sandbox docker
