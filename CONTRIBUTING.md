# How to contribute to Jugnoo

## Report a bug

Open an [issue](https://github.com/pixpro009/jugnoo/issues/new/choose) with the command you ran, the message you got and your config file. Remove anything private first. For a security problem, follow the [security policy](SECURITY.md) instead.

## Change the code

1. Fork the repository and make a branch.
2. Install it from your copy:

   ```bash
   pip install -r requirements.txt
   ```

3. Make one change at a time.
4. Run the checks. They need PHP and use only the practice site on your computer:

   ```bash
   python3 scripts/selftest.py
   ```

5. Open a pull request and say what changed and why.

If you change how something works, update `README.md` and `SKILL.md` too, because Claude reads `SKILL.md`.

## Limits that stay

Jugnoo is built to be polite. I will not accept a change that:

- gets around logins, CAPTCHAs, blocks or search limits
- ignores robots.txt or removes the wait between requests
- collects phone numbers, emails or other contact details
- removes the note about a site's terms

## Licence

Your code will be shared under the [MIT licence](LICENSE) of this project. If you copy notes or code from another project, its licence must allow it. Add it to [licenses/SOURCES.md](licenses/SOURCES.md).

Please also read the [code of conduct](CODE_OF_CONDUCT.md).
