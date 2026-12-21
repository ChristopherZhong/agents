# Sync Merge and Completeness Check

This reference holds Steps 7 and 8 of the `sync-agents` skill.

## Step 7 — Merge

Merge into a scratch copy. `git merge-file` rewrites its first argument, so
merging in place would leave conflict markers in the consumer's file.

For a payload file:

```shell
git -C <tmpdir> show <base_tree>:<path> > <base>
git -C <tmpdir> show <new_tree>:<path> > <theirs>
cp <local> <scratch>
git merge-file --diff3 <scratch> <base> <theirs>
```

For a recorded bundle file, use `<base_optional>` and `<new_optional>` in
place of `<base_tree>` and `<new_tree>`, and use the upstream path
`<bundle>/<path>`.

Exit status 0 means clean: move `<scratch>` over `<local>`.

Non-zero means conflict: show the conflicting hunks from `<scratch>`, propose a
resolution, and stop without writing. The local file must be byte-identical to
how it started.

Resolve each conflict hunk line by line in the scratch copy. Use an editor, or
a script that bounds each replacement by the exact marker lines of one hunk.
Never use an unbounded regex replacement across a whole file. A greedy
multiline match can delete every section after a hunk, markers included. A
marker-absence check then passes vacuously and proves nothing.

When the merge conflicts, keep a copy of the `git merge-file` output before
you resolve any hunk. Run the completeness check in Step 8 before Step 9
writes any merged file.

## Step 8 — Check merged-file completeness

1. Compare the resolved file with the pre-resolution copy. Outside the resolved
   hunks, the resolved file must be byte-identical to the `git merge-file`
   scratch output. Each differing region must lie inside one resolved hunk.
1. List each heading and section in the local file and in the payload. Each
   heading and section must appear in the merged file, unless a classified
   upstream deletion explains the absence.
1. Confirm that the merged file ends with the same final section as expected.
1. Compare the line count of the merged file with both sources. Flag a sharp
   drop in line count and re-examine the file. Do not write the file until you
   explain the drop. A 69-line source file that resolves to 9 lines fails this
   check.

Keep the scratch copies until after Step 9 writes and you verify the write.
Delete the scratch copies after verification.
