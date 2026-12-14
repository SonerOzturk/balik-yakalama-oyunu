#!/bin/bash
set -eu
cd "$(dirname "$0")"
gradle --no-daemon assembleRelease bundleRelease
