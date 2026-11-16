export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: {enabled: true},
  ssr: false,
  modules: ['@pinia/nuxt'],
  css: ['~/app.scss'],
  routeRules: {
    '/**': {
      headers: {
        'X-Content-Type-Options': 'nosniff',
        'X-Frame-Options': 'DENY',
        'Referrer-Policy': 'strict-origin-when-cross-origin',
        'Strict-Transport-Security': 'max-age=31536000',
        'Content-Security-Policy': [
          "default-src 'self'",
          "script-src 'self' 'unsafe-inline'",
          "style-src 'self' 'unsafe-inline'",
          "img-src 'self' data:",
          "connect-src 'self'",
          "object-src 'none'",
          "base-uri 'self'",
          "form-action 'self'"
        ].join('; ')
      }
    },
    '/bff/**': {
      headers: {'Cache-Control': 'no-store'}
    }
  },
  serverHandlers: [{
    route: '/bff/**',
    handler: '#server/index.ts',
    middleware: false
  }],
  app: {
    head: {
      htmlAttrs: {lang: 'en'},
      meta: [
        {charset: 'utf-8'},
        {'http-equiv': 'X-UA-Compatible', content: 'IE=edge'},
        {name: 'viewport', content: 'width=device-width,initial-scale=1.0'}
      ],
      link: [
        {rel: 'icon', href: '/favicon.ico'}
      ]
    }
  }
})
