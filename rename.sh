#!/bin/bash

usage="\
Usage: $0 [OPTIONS] FROM TO

  MAIN ARGUMENTS:
    FROM   String to be replaced
    TO     Replacement

  OPTIONS:
    -h           Print this message and exit.
"

# OPTIONS
while getopts 'h' OPTION
do
    case $OPTION in
        ?) flagh=1 ;;
    esac
done
shift $(($OPTIND -1))

from=$1
to=$2

( \
    [ "$flagh" ] || \
    [ "$#" -lt 2 ] || \
    [ "$#" -gt 2 ] || \
    ( [ "$flag1" ] && [ "$flag2" ] ) ) && { echo "$usage"; exit 1; }

shopt -s globstar

# Rename files
rename $from $to packages/**/*.*
rename $from $to packages/*
rename $from $to packages/*/scripting/*

# Rename in files
sed -i "s/$from/$to/g" doc/**/*.*
sed -i "s/$from/$to/g" packages/**/*.*
sed -i "s/$from/$to/g" projects/**/*.*
