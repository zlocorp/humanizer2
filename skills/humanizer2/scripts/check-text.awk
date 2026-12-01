# Copyright (c) 2026 zlocorp. SPDX-License-Identifier: GPL-3.0-only
# awk -f check-text.awk LIMIT|- 'literal|anchors' 'candidate' ['candidate' ...]
function word_count(text,    n) {
    while (match(text, /[[:alnum:]А-Яа-яЁё]+([-’'][[:alnum:]А-Яа-яЁё]+)*/)) {
        n++
        text = substr(text, RSTART + RLENGTH)
    }
    return n + 0
}
BEGIN {
    limit = ARGV[1]
    if (ARGC < 4 || (limit != "-" && limit !~ /^[0-9]+$/)) {
        print "Usage: word limit (or -), pipe-separated anchors, one or more complete candidates." > "/dev/stderr"
        exit 2
    }
    if (tolower("Ё") != "ё" || word_count("один—два") != 2) {
        for (i = 2; i < ARGC; i++) {
            if (ARGV[i] ~ /[^ -~[:space:]]/) {
                print "This AWK lacks UTF-8 support. Use another local counter or check the text manually." > "/dev/stderr"
                exit 2
            }
        }
    }
    count = split(tolower(ARGV[2]), anchor, /[|]/)
    for (i = 3; i < ARGC; i++) {
        candidate = ARGV[i]
        if (candidate !~ /[^[:space:]]/) continue
        valid = 1
        if (limit != "-" && (words = word_count(candidate)) > limit + 0) {
            print "Candidate", i-2, "exceeds the limit by", words-limit, "words." > "/dev/stderr"
            valid = 0
        }
        folded = tolower(candidate)
        for (j = 1; j <= count; j++) {
            if (!index(folded, anchor[j])) {
                print "Candidate", i-2, "lacks:", anchor[j] > "/dev/stderr"
                valid = 0
            }
        }
        if (valid) { print candidate; exit 0 }
    }
    print "No candidate passed. Revise and check again." > "/dev/stderr"
    exit 1
}
