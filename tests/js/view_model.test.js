// Tests for the tab's view model; run with `node --test tests/js/*.test.js`.
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const FILE = path.join(
    __dirname,
    "../../octoprint_eeprom_marlin/static/js/eeprom_marlin.js"
);

/** The few parts of Knockout the view model needs; computeds run on every read. */
const observable = (value) => {
    const subscribers = [];
    const access = (...args) => {
        if (!args.length) return value;
        value = args[0];
        subscribers.forEach((callback) => callback(value));
        return undefined;
    };
    access.subscribe = (callback) => subscribers.push(callback);
    return access;
};
const observableArray = (items) => {
    const access = observable(items || []);
    access.push = (item) => access().push(item);
    return access;
};
const computed = (read) => () => read();
const ko = {
    observable,
    observableArray,
    computed,
    pureComputed: computed,
    mapping: {fromJS: (value) => ({...value}), toJS: (value) => ({...value})}
};

/** Build the view model as OctoPrint does; `reply` answers the next API command. */
const build = (reply) => {
    const notices = [];
    const element = {
        0: undefined,
        on: () => element,
        modal: () => element,
        hasClass: () => false,
        collapse: () => element
    };
    const context = {
        console,
        ko,
        OCTOPRINT_VIEWMODELS: [],
        $: (target) => (typeof target === "function" ? target() : element),
        _: {sprintf: (text) => text},
        gettext: (text) => text,
        PNotify: function (options) {
            notices.push(options);
        },
        document: {
            getElementById: () => ({
                files: Object.assign([{}], {item: () => ({})})
            })
        },
        FileReader: function () {
            this.readAsText = () => this.onload({target: {result: "{}"}});
        },
        OctoPrint: {
            simpleApiCommand: () => ({done: (callback) => callback(reply)})
        }
    };
    vm.createContext(context);
    vm.runInContext(fs.readFileSync(FILE, "utf8"), context);
    const {construct: ViewModel} = context.OCTOPRINT_VIEWMODELS[0];
    const model = new ViewModel([{}, {}, {}, {}]);
    model.eeprom.steps.X(80);
    model.unsaved(true);
    return {model, notices};
};

// What the server answers: the values themselves are one level down.
const RESTORED = {
    success: true,
    name: "backup",
    eeprom: {steps: {command: "M92", params: {X: 160}}}
};

test("the editor shows the values of a restored backup", () => {
    const {model, notices} = build(RESTORED);

    model.restore_backup("backup");

    assert.equal(model.eeprom.steps.X(), 160);
    assert.equal(model.unsaved(), false);
    assert.equal(notices[0].type, "success");
});

test("the editor shows the values of an uploaded backup", () => {
    const {model, notices} = build(RESTORED);

    model.restore_from_upload();

    assert.equal(model.eeprom.steps.X(), 160);
    assert.equal(model.unsaved(), false);
    assert.equal(notices[0].type, "success");
});

test("a failed restore leaves the editor alone", () => {
    const {model, notices} = build({success: false, error: "missing"});

    model.restore_backup("backup");

    assert.equal(model.eeprom.steps.X(), 80);
    assert.equal(model.unsaved(), true);
    assert.equal(notices[0].type, "error");
});

test("every click switches between the editor and the backups", () => {
    const {model} = build();
    const seen = [1, 2, 3, 4].map(() => {
        model.toggle_backup();
        return model.backup_open();
    });

    assert.deepEqual(seen, [true, false, true, false]);
});
