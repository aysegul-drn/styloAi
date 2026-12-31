const { withAndroidManifest } = require('expo/config-plugins');

/**
 * Adds Android Share Sheet (ACTION_SEND for text/plain URLs),
 * camera/gallery package visibility <queries> for Android 11+,
 * maxSdkVersion on READ_EXTERNAL_STORAGE, and usesCleartextTraffic="true".
 */
module.exports = function withAndroidShareAndLan(config) {
  return withAndroidManifest(config, (modConfig) => {
    const manifest = modConfig.modResults.manifest;

    // Ensure Android 11+ can discover Camera & Gallery apps
    manifest.queries = manifest.queries || [];
    const queriesObj = manifest.queries[0] || { intent: [] };
    queriesObj.intent = queriesObj.intent || [];

    const ensureQueryIntent = (actionName, options = {}) => {
      const exists = queriesObj.intent.some(
        (item) =>
          (item.action || []).some((a) => a.$ && a.$['android:name'] === actionName) &&
          (!options.scheme ||
            (item.data || []).some((d) => d.$ && d.$['android:scheme'] === options.scheme)) &&
          (!options.mimeType ||
            (item.data || []).some((d) => d.$ && d.$['android:mimeType'] === options.mimeType))
      );
      if (!exists) {
        const entry = {
          action: [{ $: { 'android:name': actionName } }],
        };
        if (options.categories && options.categories.length > 0) {
          entry.category = options.categories.map((cat) => ({
            $: { 'android:name': cat },
          }));
        }
        if (options.mimeType || options.scheme) {
          const dataAttrs = {};
          if (options.mimeType) dataAttrs['android:mimeType'] = options.mimeType;
          if (options.scheme) dataAttrs['android:scheme'] = options.scheme;
          entry.data = [{ $: dataAttrs }];
        }
        queriesObj.intent.push(entry);
      }
    };

    ensureQueryIntent('android.media.action.IMAGE_CAPTURE');
    ensureQueryIntent('android.intent.action.GET_CONTENT', { mimeType: 'image/*' });
    ensureQueryIntent('android.intent.action.PICK', { mimeType: 'image/*' });
    ensureQueryIntent('android.intent.action.VIEW', {
      scheme: 'https',
      categories: ['android.intent.category.DEFAULT', 'android.intent.category.BROWSABLE'],
    });
    ensureQueryIntent('android.intent.action.VIEW', {
      scheme: 'http',
      categories: ['android.intent.category.DEFAULT', 'android.intent.category.BROWSABLE'],
    });
    manifest.queries[0] = queriesObj;

    // Cap READ_EXTERNAL_STORAGE to API 32 so Android 13+ uses READ_MEDIA_IMAGES / Photo Picker cleanly
    manifest['uses-permission'] = manifest['uses-permission'] || [];
    for (const perm of manifest['uses-permission']) {
      if (perm.$ && perm.$['android:name'] === 'android.permission.READ_EXTERNAL_STORAGE') {
        perm.$['android:maxSdkVersion'] = '32';
      }
    }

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
