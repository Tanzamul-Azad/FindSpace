import { expect, it } from 'vitest';
import { association } from './app-associations';

const release = {
  SITE_STAGE: 'live',
  ANDROID_PACKAGE: 'org.example.homes',
  ANDROID_CERT_SHA256: Array(32).fill('ab').join(':'),
  IOS_APP_ID: 'AB12345678.org.example.homes',
};
it('does not claim a domain for missing, preview or malformed store identities', () => {
  for (const platform of ['android', 'ios'] as const) {
    expect(association(platform, { ...release, SITE_STAGE: 'preview' })).toBeNull();
    expect(association(platform, { SITE_STAGE: 'live' })).toBeNull();
  }
  expect(association('android', { ...release, ANDROID_CERT_SHA256: '12:34' })).toBeNull();
  expect(association('android', { ...release, ANDROID_PACKAGE: 'aa.*' })).toBeNull();
  expect(association('ios', { ...release, IOS_APP_ID: 'AB12345678.org.*' })).toBeNull();
});
it('links the release certificate and limits Apple links to public listing detail', () => {
  expect(association('android', release)).toEqual([
    {
      relation: ['delegate_permission/common.handle_all_urls'],
      target: {
        namespace: 'android_app',
        package_name: release.ANDROID_PACKAGE,
        sha256_cert_fingerprints: [release.ANDROID_CERT_SHA256.toUpperCase()],
      },
    },
  ]);
  expect(association('ios', release)).toMatchObject({
    applinks: {
      details: [
        {
          appIDs: [release.IOS_APP_ID],
          components: [
            { '/': '/bn/listing/*/*', exclude: true },
            { '/': '/bn/listing/*' },
            { '/': '/en/listing/*/*', exclude: true },
            { '/': '/en/listing/*' },
          ],
        },
      ],
    },
  });
});
