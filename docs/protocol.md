# Image clipboard experiment

The Android patch is based on KDE Connect Android commit `46dcdb12b122b3a57d91432c25213378f35d15ce`. The two alternative senders are GSConnect 74 on GNOME Wayland and KDE Connect Qt at `7c150e50d4e9bf657d7394649bfacc1aaac79fed`. Only one desktop implementation should run during a test.

## Wire format

The extension uses the existing paired KDE Connect transport and advertises `kdeconnect.clipboard.image` in both directions. This is a proposed protocol. The message body distinguishes consent from binary content.

| From | JSON body | Payload | When |
| --- | --- | --- | --- |
| Desktop | `{"request":true}` | None | Request current consent on a new capable connection |
| Android | `{"enabled":true}` | None | Opted in on a new connection, preference change or response to request |
| Android | `{"enabled":false}` | None | Opted out, plugin disabled on a live connection or response to request |
| Desktop | `{"mimeType":"image/png"}` | PNG bytes | Fresh image after both sides opt in |

The transport supplies `payloadSize` and `payloadTransferInfo` outside the body and can add its own fields. A device's advertised capabilities alone do not grant consent. Initial sender state is off. A new connection must obtain fresh consent. When GSConnect replaces the LAN channel without a new connected callback, a fresh PNG offer can trigger the same request again. The sender waits at most two seconds, checks the selection and current channel again, and drops the offer on refusal or timeout. No filenames, image URLs, base64 payloads, cloud service, retry queue or image history are required.

On GNOME, an offer belongs to the channel that was active when the clipboard owner changed. A replacement channel requires a fresh copy. When both PNG and text are available, each connected peer with sending enabled receives one representation. Peers that chose PNG share a single read. Text-only peers can still receive the text. A password-manager hint or file list suppresses both. Before reading PNG bytes, the sender rechecks the choices after the slowest confirmation.

The image payload is a static non-interlaced PNG up to 8,388,608 bytes, 4,096 pixels per edge and 8,388,608 pixels in total. The Android reader checks the signature, IHDR, size and dimension bounds, chunk framing and CRCs, compressed scanline lengths and filter bytes. It limits chunk count to 8,192. This is a restricted interoperability profile, not a general PNG decoder. A valid frame is stored in the app cache and shared via the existing FileProvider and Android clipboard. Losing a transfer or disabling reception leaves the previous clipboard intact. Other applications can read the URI according to Android's clipboard grants.
