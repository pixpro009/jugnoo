# Security policy

## Which version is covered

Only the latest version on the `main` branch is supported. Fixes are made there.

## How to report a problem

Please do not open a public issue for a security problem.

Email pixpro009@gmail.com with the subject "Security: Jugnoo". If you see a "Report a vulnerability" button on the Security tab of this repository, you can use that instead.

Please include:

- what you found and where (file, page or link)
- the steps to see it again
- what someone could do with it

I work on this alone, so I cannot promise a fixed reply time. I read every report, and I will tell you when it is fixed. Please give me a fair chance to fix it before you share it in public.

## What counts as a security problem

- a web page or config file that can make Jugnoo run code, or write files outside the folder given in `--out`
- a way to make Jugnoo ignore robots.txt, a login, a CAPTCHA or a search limit
- phone numbers or emails that reach the output even though Jugnoo should remove them
- a known security hole in a package that Jugnoo uses

A website that Jugnoo cannot read is a normal bug. Please open an issue for that.

## Rules for everyone who changes this repository

- Never commit passwords, API keys, tokens or private links. Deleting them later does not remove them from the history.
- If a key is committed by mistake, replace the key first, then clean up the file.
- Do not commit files from `runs/`. They hold collected records. The folder is already in `.gitignore`.
- Use only the invented people of the practice site in tests and examples, never real records.
