import 'dart:convert';
import 'dart:io';

import 'package:serverpod/serverpod.dart';

/// Tells the page where the API is. The address differs between a laptop and the cloud.
class PageConfigRoute extends Route {
  PageConfigRoute(this.apiUrl) : super(methods: {Method.get});

  final String apiUrl;

  @override
  Result handleCall(Session session, Request request) => Response.ok(
    headers: Headers.build(
      (h) => h.cacheControl = CacheControlHeader(noStore: true),
    ),
    body: Body.fromString(
      jsonEncode({'apiUrl': apiUrl}),
      mimeType: MimeType.json,
    ),
  );
}

/// Limits what the page may load and talk to.
///
/// Submitted Python runs in a worker inside the visitor's own browser tab. That worker
/// may only reach this site, so code copied from a stranger's shared run cannot send
/// anything elsewhere or touch the visitor's local network. The page around it may also
/// call the API, the visitor's own Ollama, and the hosts the in-browser model comes from.
class PageSecurityMiddleware extends MiddlewareObject {
  PageSecurityMiddleware(String apiUrl)
    : _pagePolicy = _policy(
        "'self' $apiUrl http://localhost:* http://127.0.0.1:* "
        'https://huggingface.co https://*.huggingface.co https://*.hf.co '
        'https://raw.githubusercontent.com',
      );

  static const pythonWorker = '/py-worker.js';

  final String _pagePolicy;
  final String _pythonPolicy = _policy("'self'");

  static String _policy(String connect) => [
    "default-src 'self'",
    "script-src 'self' 'wasm-unsafe-eval'",
    'connect-src $connect',
    "img-src 'self' data:",
    "object-src 'none'",
    "base-uri 'none'",
    "form-action 'none'",
    "frame-ancestors 'none'",
  ].join('; ');

  @override
  Handler call(Handler next) => (Request request) async {
    final result = await next(request);
    if (result is! Response) return result;
    final python = request.url.path == pythonWorker;
    return result.copyWith(
      headers: result.headers.transform((h) {
        h['Content-Security-Policy'] = [python ? _pythonPolicy : _pagePolicy];
        h['X-Content-Type-Options'] = ['nosniff'];
        h['Referrer-Policy'] = ['no-referrer'];
      }),
    );
  };
}

/// Adds the KIRA.UNIT page, its files and its security headers to the web server.
void addWebApp(Serverpod pod) {
  final api = pod.config.apiServer;
  final apiUrl = Uri(
    scheme: api.publicScheme,
    host: api.publicHost,
    port: api.publicPort,
  ).toString();
  final app = Directory('web/app');
  final page = File('web/app/index.html');

  pod.webServer.addMiddleware(PageSecurityMiddleware(apiUrl).call, '/');
  pod.webServer.addRoute(PageConfigRoute(apiUrl), '/config.json');
  // Python, pytest and the in-browser model runner. They only change with a new
  // version, so a day of caching is safe and saves a 14 MB download on return visits.
  pod.webServer.addRoute(
    StaticRoute.directory(
      Directory('web/app/vendor'),
      cacheControlFactory: StaticRoute.public(maxAge: const Duration(days: 1)),
    ),
    '/vendor',
  );
  pod.webServer.addRoute(
    StaticRoute.file(page, cacheControlFactory: StaticRoute.privateNoCache()),
    '/',
  );
  // A shared run, /r/<id>, is the same page; it reads the ID from the address.
  pod.webServer.addRoute(
    StaticRoute.file(page, cacheControlFactory: StaticRoute.privateNoCache()),
    '/r/:id',
  );
  pod.webServer.addRoute(
    StaticRoute.directory(
      app,
      cacheControlFactory: StaticRoute.privateNoCache(),
    ),
    '/',
  );
}
