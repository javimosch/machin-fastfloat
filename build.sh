#!/bin/sh
set -e
machin build ff.src -o machin-fastfloat 2>&1 || machin ff.src -o machin-fastfloat
