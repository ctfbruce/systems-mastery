# Systems Mastery

Learn C, Linux internals, hardware, algorithms and SystemVerilog by doing. The lessons, editor and grader run on your own computer and open in your browser.

## Quick start

You need Git and either Podman or Docker.

```sh
git clone https://github.com/ctfbruce/systems-mastery.git
cd systems-mastery
./container setup
./container start
```

Open <http://127.0.0.1:8731/> and choose **Start coding**.

- `./container setup` runs once. It builds an image with the compilers and simulators, about 1 GB, then checks that grading works.
- `./container stop` stops the site. Your progress stays in `~/.local/share/systems-mastery`.
- After `git pull`, stop and start again.
- If port 8731 is busy, run `MASTERY_PORT=8732 ./container start`.

This was checked on Ubuntu 26.04 with Podman and with Docker. macOS and Windows are untested.

## Without a container

On Linux with Python 3.10+, GCC, Bubblewrap and util-linux, run `./mastery`. The guide lists the [full requirements](docs/guide.md#requirements).

## More

The [guide](docs/guide.md) covers the course, the optional CPU course, your own editor and the tests.
