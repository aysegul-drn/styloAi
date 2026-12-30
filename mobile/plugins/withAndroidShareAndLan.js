const { withAndroidManifest } = require('expo/config-plugins');

/**
 * Adds Android Share Sheet (ACTION_SEND for text/plain URLs) and
 * usesCleartextTraffic="true" (for local FastAPI LAN testing) to AndroidManifest.xml.
 */
module.exports = function withAndroidShareAndLan(config) {
  return withAndroidManifest(config, (modConfig) => {
    const manifest = modConfig.modResults.manifest;
    const app = manifest.application && manifest.application[0];
    if (!app) {
      return modConfig;
    }

    app.$['android:usesCleartextTraffic'] = 'true';

    const mainActivity = (app.activity || []).find(
      (act) => act.$ && act.$['android:name'] === '.MainActivity'
    );

    if (mainActivity) {
      mainActivity['intent-filter'] = mainActivity['intent-filter'] || [];
      const alreadyHasSend = mainActivity['intent-filter'].some((filter) =>
        (filter.action || []).some(
          (a) => a.$ && a.$['android:name'] === 'android.intent.action.SEND'
        )
      );

      if (!alreadyHasSend) {
        mainActivity['intent-filter'].push({
          action: [{ $: { 'android:name': 'android.intent.action.SEND' } }],
          category: [{ $: { 'android:name': 'android.intent.category.DEFAULT' } }],
          data: [{ $: { 'android:mimeType': 'text/plain' } }],
        });
      }
    }

    return modConfig;
  });
};
