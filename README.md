# rdpyqt

Microsoft RDP client built with Python, [Twisted](https://twisted.org/) and [PyQt6](https://www.riverbankcomputing.com/software/pyqt/).

It is forked from https://github.com/citronneur/rdpy.
While rdpy has various commands, this project only includes the RDP client.

## Installation

```sh
pip install rdpyqt
```

## Usage

```sh
rdpyqt6 [options] ip[:port]
```

### Options

| Option | Description                                   | Default  |
|--------|-----------------------------------------------|----------|
| `-u`   | Username                                      | (empty)  |
| `-p`   | Password                                      | (empty)  |
| `-d`   | Domain                                        | (empty)  |
| `-w`   | Width of screen                               | `1280`   |
| `-l`   | Height of screen                              | `1024`   |
| `-f`   | Enable full screen mode                       | `False`  |
| `-k`   | Keyboard layout (`en` or `fr`)                | auto     |
| `-o`   | Optimized session (disable costly effects)    | `False`  |
| `-r`   | Recorded Session Scenario file path           | (none)   |

Example:

```sh
rdpyqt6 -u user -p password -d domain -w 1920 -l 1080 192.168.1.1:3389
```
