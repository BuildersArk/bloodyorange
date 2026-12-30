# Security

bloodyorange runs code you give it, inside a locked-down Docker container. A way for that code to reach the network, the host's files or anything outside its container is a security bug, and we want to know.

A hostile program can still fake or disturb its own race, for example by slowing the others down. That isn't an escape, but don't trust a result for code you don't trust.

**Please don't open a public issue.** Use **Report a vulnerability** in the repository's **Security** tab. Include the steps to reproduce it, your operating system and your Docker version.

Only the latest release gets fixes. Weaknesses in Docker itself should go to Docker, and weaknesses in Blood to the [Blood project](https://github.com/anomalyco/blood).
