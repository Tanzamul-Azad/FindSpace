// Serve associations only after the operator supplies an approved release identity.
// No defaults tie a preview host or a development certificate to the production origin.
type Configuration = {
  SITE_STAGE?: string | undefined;
  ANDROID_PACKAGE?: string | undefined;
  ANDROID_CERT_SHA256?: string | undefined;
  IOS_APP_ID?: string | undefined;
};

export function association(platform: 'android' | 'ios', env: Configuration) {
  if (env.SITE_STAGE !== 'live') return null;
  if (platform === 'android') {
    const name = env.ANDROID_PACKAGE;
    const cert = env.ANDROID_CERT_SHA256;
    if (
      !name ||
      !/^[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z][a-zA-Z0-9_]*)+$/.test(name) ||
      !cert ||
      !/^(?:[0-9A-F]{2}:){31}[0-9A-F]{2}$/i.test(cert)
    )
      return null;
    return [
      {
        relation: ['delegate_permission/common.handle_all_urls'],
        target: {
          namespace: 'android_app',
          package_name: name,
          sha256_cert_fingerprints: [cert.toUpperCase()],
        },
      },
    ];
  }
  const id = env.IOS_APP_ID;
  if (!id || !/^[A-Z0-9]{10}\.[a-zA-Z0-9-]+(\.[a-zA-Z0-9-]+)+$/.test(id)) return null;
  return {
    applinks: {
      details: [
        {
          appIDs: [id],
          components: ['bn', 'en'].flatMap((lang) => [
            { '/': '/' + lang + '/listing/*/*', exclude: true },
            { '/': '/' + lang + '/listing/*' },
          ]),
        },
      ],
    },
  };
}

export function associationResponse(platform: 'android' | 'ios') {
  const body = association(platform, {
    SITE_STAGE: process.env.SITE_STAGE,
    ANDROID_PACKAGE: process.env.ANDROID_PACKAGE,
    ANDROID_CERT_SHA256: process.env.ANDROID_CERT_SHA256,
    IOS_APP_ID: process.env.IOS_APP_ID,
  });
  return body
    ? Response.json(body, { headers: { 'Cache-Control': 'public, max-age=300' } })
    : new Response(null, { status: 404, headers: { 'Cache-Control': 'no-store' } });
}
