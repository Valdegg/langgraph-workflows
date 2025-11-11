#!/bin/bash
# Convenience script to run all tests from the root directory

cd "$(dirname "$0")/tests" && python run_tests.py

