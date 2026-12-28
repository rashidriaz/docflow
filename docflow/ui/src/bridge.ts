import type { DocFlowBridge } from "./types.js";

// QWebChannel is loaded globally via a plain <script> tag (public/qwebchannel.js,
// Qt's own bundled file -- see index.html) rather than an ES import, since it's
// not published as an npm package.
type QWebChannelCtor = new (
  transport: unknown,
  callback: (channel: { objects: { bridge: DocFlowBridge } }) => void,
) => void;
declare const QWebChannel: QWebChannelCtor;

function connectQtBridge(): Promise<DocFlowBridge | null> {
  return new Promise((resolve) => {
    const transport = window.qt?.webChannelTransport;
    if (!transport) {
      resolve(null);
      return;
    }
    new QWebChannel(transport, (channel) => {
      resolve(channel.objects.bridge);
    });
  });
}

export async function connectBridge(): Promise<DocFlowBridge> {
  const real = await connectQtBridge();
  if (real) return real;
  const { createDemoBridge } = await import("./demoBridge.js");
  return createDemoBridge();
}
