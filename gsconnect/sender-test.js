// SPDX-License-Identifier: GPL-2.0-or-later
// Run with test.py on a disposable fixture. No user clipboard, settings or network.
import 'gi://Gdk?version=3.0';
import Gtk from 'gi://Gtk?version=3.0';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import Meta from 'gi://Meta';
import Config from './config.js';
import * as Core from './service/core.js';
import Clipboard from './service/components/clipboard.js';
import plugins from './service/plugins/index.js';
import {Clipboard as Portal} from './shell/clipboard.js';
import {setup} from './setup-menu.js';

globalThis._ = value => value;
globalThis.HAVE_GNOME = true;
const errors = [];
globalThis.debug = error => errors.push(error);
Gio.bus_watch_name = () => 0;
Config.GSCHEMA = Gio.SettingsSchemaSource.new_from_directory(
    GLib.build_filenamev([GLib.get_current_dir(), 'schemas']), null, false);
const {Metadata, default: Plugin} = await import('./service/plugins/clipboard.js');
plugins.clipboard = {Metadata};
const IMAGE = 'kdeconnect.clipboard.image';
const PNG = 'image/png';
const sample = GLib.base64_decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=');
const clipboard = globalThis.fakeClipboard = new Clipboard();
let checks = 0;
function check(ok, message) {
    if (!ok)
        throw new Error(message);
    checks++;
}

// Simulate the Mutter selection and call the real portal method. Provide the
// binary GVariant reply to the component without starting a bus.
let mimeTypes = [PNG];
let selectionBytes = sample;
let reads = 0;
let waitRead = null;
let text = 'abc';
const selection = {
    transfer_async(type, mime, cap, stream, cancellable, done) {
        check(type === Meta.SelectionType.SELECTION_CLIPBOARD && mime === PNG, 'portal arguments');
        check(cap === 8388609, 'Mutter read is bounded');
        const bytes = selectionBytes;
        const finish = () => {
            stream.write_all(bytes.subarray(0, cap), null);
            done(selection, {});
        };
        if (waitRead)
            waitRead(finish);
        else
            finish();
    },
    transfer_finish() {},
};
const proxy = clipboard._clipboard = new Gio.DBusProxy({
    g_bus_type: Gio.BusType.SESSION,
    g_name: 'org.example.FakeClipboard',
    g_interface_name: 'org.example.FakeClipboard',
    g_object_path: '/org/example/FakeClipboard',
});
proxy.call = async (name, args) => {
    if (name === 'GetMimetypes')
        return new GLib.Variant('(as)', [mimeTypes]);
    if (name === 'GetText')
        return new GLib.Variant('(s)', [text]);
    check(name === 'GetValue', 'unexpected D-Bus call');
    reads++;
    let result;
    const portal = {_selection: selection, _serviceOwner: ':1.23'};
    await Portal.prototype.GetValueAsync.call(portal, args.deepUnpack(), {
        get_sender() { return ':1.23'; },
        return_value(reply) { result = reply; },
    });
    check(result.get_type_string() === '(ay)', 'binary D-Bus tuple');
    return result;
};

function makeDevice(id, capable = true) {
    const device = new GObject.Object();
    device.settings = new Gio.Settings({
        settings_schema: Config.GSCHEMA.lookup('org.gnome.Shell.Extensions.GSConnect.Device', false),
        path: '/tests/' + id + '/',
    });
    device.settings.set_strv('incoming-capabilities', capable ? [IMAGE] : []);
    device.connected = device.paired = true;
    device.add_action = device.remove_action = device.removeMenuAction = () => {};
    device.packets = [];
    device.sendPacket = packet => device.packets.push(packet);
    device.uploads = [];
    device.channel = {
        async upload(packet, stream, size, cancellable) {
            const bytes = stream.read_bytes(size, null).get_data();
            stream.close(null);
            device.uploads.push({packet, bytes, size, cancellable});
            if (device.stall)
                await new Promise(resolve => cancellable.connect(() => resolve()));
        },
    };
    device.createTransfer = () => new Core.Transfer({device});
    device.plugin = new Plugin(device);
    device.plugin.connected();
    device.enable = (enabled, extra = {}) => {
        device.plugin.handlePacket(new Core.Packet({type: IMAGE, body: {enabled}, ...extra}));
    };
    return device;
}

async function copy(types = [PNG], bytes = sample) {
    mimeTypes = types;
    selectionBytes = bytes;
    await clipboard._onOwnerChange(proxy);
    await Promise.resolve();
}

let denied = false;
Portal.prototype.GetValueAsync.call({_selection: selection, _serviceOwner: ':1.23'}, [PNG], {
    get_sender() { return ':1.99'; },
    return_dbus_error(name) { denied = name.endsWith('.AccessDenied'); },
});
check(denied, 'reject callers other than the watched service owner');
check(Metadata.incomingCapabilities.includes(IMAGE) && Metadata.outgoingCapabilities.includes(IMAGE),
    'advertise both directions');
const phone = makeDevice('phone');
const old = makeDevice('old', false);
const tablet = makeDevice('tablet');
check(phone.packets.length === 1 && phone.packets[0].type === IMAGE &&
    phone.packets[0].body.request === true && old.packets.length === 0, 'capability gating');
const settings = phone.plugin.settings;
check(settings.get_boolean('send-images') === false, 'off by default');
const menu = Gtk.Builder.new_from_file('menu.ui').get_object('clipboard-sync-menu');
const actions = new Gio.SimpleActionGroup();
setup.call({actions, clipboard_sync: {get_menu_model: () => menu}}, settings, _);
check(menu.get_item_attribute_value(menu.get_n_items() - 1, 'action', null).unpack() ===
    'settings.send-images', 'the existing clipboard menu exposes image opt-in');
actions.activate_action('send-images', null);
check(settings.get_boolean('send-images') && !tablet.plugin.settings.get_boolean('send-images'),
    'menu action is per device');
actions.activate_action('send-images', null);
phone.enable(true);
settings.set_boolean('send-content', true);
await copy();
await copy([PNG, 'text/plain']);
check(phone.packets.at(-1).body.content === text, 'mixed MIME text when images are off');
settings.set_boolean('send-content', false);
settings.set_boolean('send-images', true);
await copy();
settings.set_boolean('send-content', true);
phone.enable(false);
await copy();
phone.enable('true');
await copy();
phone.enable(true, {payloadSize: 4, payloadTransferInfo: {port: 1739}});
await copy();
phone.enable(true, {body: {enabled: true, request: true}});
await copy();
phone.enable(true);
await clipboard._onOwnerChange();
for (const type of ['text/uri-list', 'x-special/gnome-copied-files', 'application/x-kde-cutselection'])
    await copy([PNG, type]);
for (const hint of ['x-kde-passwordManagerHint', 'application/x-kde-passwordmanagerhint']) {
    const before = phone.packets.length;
    await copy([PNG, hint, 'text/plain']);
    check(reads === 0 && phone.packets.length === before, 'ignore password-manager selection');
}
check(reads === 0, 'no read when disabled, pre-existing or copied file');
const beforeText = phone.packets.length;
await copy([PNG, 'text/plain']);
check(phone.uploads.length === 1 && tablet.uploads.length === 0, 'per-device opt-in');
const upload = phone.uploads[0];
check(upload.packet.type === IMAGE && JSON.stringify(upload.packet.body) === '{"mimeType":"image/png"}' &&
    upload.size === sample.length && sample.every((byte, i) => upload.bytes[i] === byte),
    'one binary PNG with the required body and size');
const output = GLib.getenv('CLIPBOARD_TEST_OUT');
if (output) {
    // Hand the synthetic transport header and actual stream to a receiver test.
    const wire = new Core.Packet({
        type: upload.packet.type,
        body: upload.packet.body,
        payloadSize: upload.size,
        payloadTransferInfo: {port: 1739},
    });
    GLib.file_set_contents(GLib.build_filenamev([output, 'image.png']), upload.bytes);
    GLib.file_set_contents(GLib.build_filenamev([output, 'image.json']), wire.serialize());
}
check(phone.packets.length === beforeText, 'no text for image');
text = 'plain text';
await copy(['text/plain']);
check(phone.packets.at(-1).body.content === text, 'plain text still works');
await copy();
phone.plugin.disconnected();
phone.plugin.connected();
check(phone.packets.at(-1).body.request === true, 'no stale text on reconnect');
await copy();
phone.enable(true);
phone.channel = {...phone.channel};
await copy();
phone.enable(true);
phone.paired = false;
await copy();
phone.paired = true;
phone.connected = false;
await copy();
phone.connected = true;
check(phone.uploads.length === 2, 'connection, pairing and channel gates');
phone.enable(true);

for (const [width, height] of [[0, 1], [1, 0], [4097, 1], [1, 4097], [4096, 2049]]) {
    const invalid = sample.slice();
    const view = new DataView(invalid.buffer, invalid.byteOffset, invalid.byteLength);
    view.setUint32(16, width);
    view.setUint32(20, height);
    await copy([PNG], invalid);
}
const interlaced = sample.slice();
interlaced[28] = 1;
await copy([PNG], interlaced);
const animated = sample.slice();
animated.set(new TextEncoder().encode('acTL'), 37);
await copy([PNG], animated);
await copy([PNG], new Uint8Array(0));
await copy([PNG], new Uint8Array(66));
await copy([PNG], sample.slice(0, -1));
const huge = new Uint8Array(8388610);
huge.set(sample);
huge.set(sample.slice(-12), 8388609 - 12);
await copy([PNG], huge);
check(phone.uploads.length === 2, 'oversize, animated, interlaced, invalid header, dimensions and truncation');

async function race(after) {
    let complete;
    const gotRead = new Promise(resolve => {
        waitRead = finish => { complete = finish; resolve(); };
    });
    const pending = copy();
    await gotRead;
    waitRead = null;
    await after();
    complete();
    await pending;
}
await race(async () => {
    text = 'newer';
    await copy(['text/plain']);
});
await race(async () => { phone.enable(false); phone.enable(true); });
await race(async () => {
    settings.set_boolean('send-images', false);
    settings.set_boolean('send-images', true);
});
check(phone.uploads.length === 2 && phone.packets.at(-1).body.content === 'newer',
    'superseded and disabled reads are discarded');
phone.stall = true;
await copy();
const active = phone.uploads.at(-1);
phone.enable(false);
check(active.cancellable.is_cancelled(), 'cancel in-flight transfer on opt-out');
phone.stall = false;
phone.enable(true);
tablet.enable(true);
tablet.plugin.settings.set_boolean('send-content', true);
tablet.plugin.settings.set_boolean('send-images', true);
const before = reads;
await copy();
check(reads === before + 1 && tablet.uploads.length === 1 && phone.uploads.length === 4,
    'single portal read for two opted-in peers');
for (const device of [tablet, phone, old])
    device.plugin.destroy();
await copy();
check(reads === before + 1, 'destroyed plugins do not request images');
// GSConnect can replace a live LAN channel without calling connected() again.
const swapped = makeDevice('swap');
swapped.plugin.settings.set_boolean('send-content', true);
swapped.plugin.settings.set_boolean('send-images', true);
swapped.enable(true);
swapped.channel = {...swapped.channel};
let questions = 0;
swapped.sendPacket = packet => {
    if (packet.type === IMAGE && packet.body.request === true) {
        questions++;
        Promise.resolve().then(() => swapped.enable(true));
    }
};
await copy();
check(questions === 1, 'request fresh consent on a replacement channel');
check(swapped.uploads.length === 1, 'send the fresh image on the new channel only after confirmation');
swapped.enable(false);
await copy();
check(swapped.uploads.length === 1 && questions === 1, 'honour explicit refusal');
swapped.channel = {...swapped.channel};
let asked;
const waiting = new Promise(resolve => { asked = resolve; });
swapped.sendPacket = packet => {
    if (packet.type === IMAGE && packet.body.request)
        asked();
};
const waitingCopy = copy();
await waiting;
const beforeCancelled = reads;
await copy(['text/plain']);
swapped.enable(true);
await waitingCopy;
check(reads === beforeCancelled && swapped.uploads.length === 1,
    'late consent cannot replay an image after a newer text copy');
await copy();
check(swapped.uploads.length === 2, 'a fresh image can use consent after the cancelled copy');
// New consent applies only to the next offer. Test both asynchronous boundaries.
await race(async () => {
    swapped.channel = {...swapped.channel};
    swapped.enable(true);
});
check(swapped.uploads.length === 2, 'a portal read cannot migrate to a replacement channel');
const originalCall = proxy.call;
proxy.call = async (...args) => {
    if (args[0] === 'GetMimetypes') {
        swapped.channel = {...swapped.channel};
        swapped.enable(true);
    }
    return originalCall(...args);
};
await copy();
proxy.call = originalCall;
check(swapped.uploads.length === 2, 'a pending MIME lookup cannot migrate either');
await copy();
check(swapped.uploads.length === 3, 'a new copy uses the newly confirmed channel');

// One selection can have different representations for different devices.
const legacy = makeDevice('legacy', false);
const refused = makeDevice('refused');
const disabled = makeDevice('disabled');
for (const device of [legacy, refused, disabled])
    device.plugin.settings.set_boolean('send-content', true);
refused.plugin.settings.set_boolean('send-images', true);
refused.enable(false);
disabled.enable(true);
const sent = [];
swapped.sendPacket = packet => sent.push(packet);
text = 'mixed selection';
await copy([PNG, 'text/plain']);
check(swapped.uploads.length === 4 && sent.length === 0, 'image peer gets only the PNG');
for (const device of [legacy, refused, disabled]) {
    check(device.packets.at(-1)?.body.content === text && device.uploads.length === 0,
        'legacy, refusing and text-only devices keep text');
}
await copy(['text/plain']);
check(sent.at(-1)?.body.content === text, 'plain copy after a mixed offer with identical text');
await copy([PNG, 'text/plain']);
await copy([PNG]);
for (const device of [legacy, refused, disabled]) {
    device.packets.length = 0;
    device.plugin.connected();
    check(!device.packets.some(packet => 'content' in packet.body), 'image clears stale fallback text');
    device.plugin.destroy();
}
// Consent can be withdrawn while another device is still choosing a format.
const slow = makeDevice('slow');
slow.plugin.settings.set_boolean('send-content', true);
slow.plugin.settings.set_boolean('send-images', true);
const slowQuestion = new Promise(resolve => {
    slow.sendPacket = packet => {
        if (packet.type === IMAGE && packet.body.request)
            resolve();
    };
});
const startReads = reads;
const negotiating = copy();
await slowQuestion;
swapped.enable(false);
slow.enable(false);
await negotiating;
check(reads === startReads, 'revocation while waiting prevents even a portal read');
slow.plugin.destroy();
swapped.plugin.destroy();
clipboard.destroy();
check(errors.length === 0, errors.join('\n'));
print('PASS GJS sender and Wayland portal (' + checks + ' assertions, simulated selection and LAN).');
