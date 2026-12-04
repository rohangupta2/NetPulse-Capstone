#!/usr/bin/env python
"""Django command-line entry point for the independent NetPulse lab."""

import os
import sys

from django.core.management import execute_from_command_line


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "netpulse_django.settings")
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
