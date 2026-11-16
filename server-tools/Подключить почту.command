#!/bin/zsh
TASK_SMTP_DIR="${0:A:h}"
/usr/bin/python3 "$TASK_SMTP_DIR/configure_smtp.py"
read -rs '?Нажмите Enter, чтобы закрыть окно.'
