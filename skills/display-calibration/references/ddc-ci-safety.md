# DDC/CI safety

## Whitelist (writable)
- 0x10 luminance
- 0x12 contrast
- 0x14 colour preset select
- 0x16/0x18/0x1A RGB gain
- 0x6C/0x6E/0x70 RGB black level

## Blocklist (hard-coded, not overridable)
- 0x04/0x08 factory resets
- 0x60 input source (can leave monitor unreachable until buttons pressed)
- 0xD6 power

## Procedure
1. Read capabilities string first; only use features the monitor reports.
2. Dump all readable VCP values to a backup JSON before the first write.
3. After every write, read back and verify.
4. Rate-limit and retry (DDC is slow and flaky).
5. Auto-restore backup on exception, Ctrl+C, or loop divergence.
6. Provide `restore` as a standalone command.

## Verification of codes
Codes above follow the MCCS spec; verify against your monitor's capabilities string. UNVERIFIED on hardware.
