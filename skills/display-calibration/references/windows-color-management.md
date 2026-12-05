# Windows color management

- v1 SDR-only; refuse if HDR on.
- Detect/warn: HDR, Auto Color Management, Night Light/f.lux, adaptive brightness, non-native resolution, active colour profiles.
- Apply LUT via ICC with vcgt tag (or dispcal output in Tier 2) loaded by OS or dispwin.
- Windows 11 24H2 Auto Color Management: vcgt honoured; gamut mapping may need MHC2 tag; profile-loading flakiness known.
- After applying, re-measure to prove LUT active; repeat after reboot and with fullscreen game/video player.
