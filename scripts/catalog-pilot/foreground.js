// Offline macOS Vision helper. Run with osascript -l JavaScript, in small batches.
ObjC.import("CoreGraphics");
ObjC.import("Vision");
ObjC.import("CoreImage");
function run(args) {
  const ctx = $.CIContext.contextWithOptions($({}));
  const cs = $.CGColorSpaceCreateDeviceRGB();
  for (let i = 0; i < args.length; i += 2) {
    try {
      const h = $.VNImageRequestHandler.alloc.initWithURLOptions(
        $.NSURL.fileURLWithPath(args[i]),
        $({}),
      );
      const req = $.VNGenerateForegroundInstanceMaskRequest.alloc.init;
      const e = Ref();
      if (!h.performRequestsError($([req]), e))
        throw Error(e[0].localizedDescription.js);
      const res = req.results.firstObject;
      const mask =
        res.generateScaledMaskForImageForInstancesFromRequestHandlerError(
          res.allInstances,
          h,
          e,
        );
      const image = $.CIImage.imageWithCVPixelBuffer(mask);
      if (
        !ctx.writePNGRepresentationOfImageToURLFormatColorSpaceOptionsError(
          image,
          $.NSURL.fileURLWithPath(args[i + 1]),
          $.kCIFormatRGBA8,
          cs,
          $({}),
          e,
        )
      )
        throw Error(e[0].localizedDescription.js);
    } catch (err) {
      console.log(args[i + 1] + ": " + err);
    }
  }
}
