# terminal-blood

A Wayland terminal in Blood: a port of [terminal](https://github.com/adelmonte/terminal) (Rust), with the same config file
(`~/.config/terminal/config.toml`), options, shortcuts and `terminal @` remote control.

    blood check && blood lint && blood test --release
    blood build -o terminal

`tests/compare` runs this and the Rust terminal in a small Wayland compositor of its own, gives both
the same input, and compares what they do and draw. The scripts expect this build at
`tests/tb` and the Rust one at `~/.local/bin/terminal-rust`.
