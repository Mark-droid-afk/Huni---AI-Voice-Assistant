# Put Huni online
1. Push this folder to a private GitHub repository. Check that `.env`, `*.db`, `data/` and `devices.json` are not listed.
2. On a host that builds Dockerfiles, create a web service from the repository.
3. Set `GROQ_API_KEY` and `INVITE_CODE` (a long random phrase, 8+ characters).
4. Add a persistent disk mounted at `/app/data`. It must be writable by the `huni` user. Without it, accounts are erased on redeploy.
5. Open the HTTPS link, choose Create account and enter the invite code.
6. On your phone, open the link and add it to the home screen.
