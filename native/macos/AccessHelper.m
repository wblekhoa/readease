// A small floating helper beside System Settings while the person grants Full
// Disk Access: the app's icon to drag into the list, one short line, a close
// control. AppKit only: no extra webview, no new window of the app, nothing
// activated. Window titles are never read (that needs Screen Recording): only
// the owner process and the bounds from the window list.
#import <Cocoa/Cocoa.h>
#include <math.h>

static const CGFloat helperWidth = 252;
static const CGFloat helperHeight = 76;
static const CGFloat helperGap = 12;
static const CGFloat helperRadius = 14;
static const NSTimeInterval followInterval = 0.25;
static const NSTimeInterval helperLifetime = 180;
static NSString *const settingsBundleId = @"com.apple.systempreferences";

// Pure placement. `s*` is the Settings window in window-list coordinates (origin
// top left of the primary display), `v*` the visible frame of its screen in
// AppKit coordinates (origin bottom left), `primaryHeight` the primary display's
// height. Beside the window on the right, else on the left, else over its right
// edge; level with its middle; always inside the visible frame.
void RDXAccessHelperPlacement(double sx, double sy, double sw, double sh, double primaryHeight,
                              double vx, double vy, double vw, double vh,
                              double pw, double ph, double *outX, double *outY) {
    double middle = primaryHeight - sy - sh / 2;
    double x = sx + sw + helperGap;
    if (x + pw > vx + vw) {
        double left = sx - helperGap - pw;
        x = left >= vx ? left : vx + vw - pw;
    }
    double y = middle - ph / 2;
    *outX = fmax(vx, fmin(x, vx + vw - pw));
    *outY = fmax(vy, fmin(y, vy + vh - ph));
}

static BOOL settingsWindow(CGRect *frame, BOOL *running) {
    NSArray<NSRunningApplication *> *apps = [NSRunningApplication runningApplicationsWithBundleIdentifier:settingsBundleId];
    *running = apps.count > 0;
    if (!*running) return NO;
    pid_t pid = apps.firstObject.processIdentifier;
    NSArray *windows = CFBridgingRelease(CGWindowListCopyWindowInfo(
        kCGWindowListOptionOnScreenOnly | kCGWindowListExcludeDesktopElements, kCGNullWindowID));
    double largest = 0;
    BOOL found = NO;
    for (NSDictionary *window in windows) {
        if ([window[(id)kCGWindowOwnerPID] intValue] != pid) continue;
        if ([window[(id)kCGWindowLayer] intValue] != 0) continue;
        CGRect bounds;
        if (!CGRectMakeWithDictionaryRepresentation((__bridge CFDictionaryRef)window[(id)kCGWindowBounds], &bounds)) continue;
        if (bounds.size.width < 200 || bounds.size.height < 200) continue;
        double area = bounds.size.width * bounds.size.height;
        if (area > largest) { largest = area; *frame = bounds; found = YES; }
    }
    return found;
}

@interface RDXAccessPanel : NSPanel
@end
@implementation RDXAccessPanel
- (BOOL)canBecomeKeyWindow { return NO; }
- (BOOL)canBecomeMainWindow { return NO; }
@end

// The icon: drag it and the bundle's file URL goes with it.
@interface RDXAccessDragView : NSView <NSDraggingSource>
@property NSImage *icon;
@property NSURL *url;
@end
@implementation RDXAccessDragView
- (NSAccessibilityRole)accessibilityRole { return NSAccessibilityImageRole; }
- (BOOL)isAccessibilityElement { return YES; }
- (BOOL)acceptsFirstMouse:(NSEvent *)event { return YES; }
- (BOOL)mouseDownCanMoveWindow { return NO; }
- (void)mouseDown:(NSEvent *)event {}
- (void)resetCursorRects { [self addCursorRect:self.bounds cursor:NSCursor.openHandCursor]; }
- (void)drawRect:(NSRect)dirty { [self.icon drawInRect:self.bounds]; }
- (void)mouseDragged:(NSEvent *)event {
    if (!self.url) return;
    NSDraggingItem *item = [[NSDraggingItem alloc] initWithPasteboardWriter:self.url];
    [item setDraggingFrame:self.bounds contents:self.icon];
    [self beginDraggingSessionWithItems:@[item] event:event source:self];
}
- (NSDragOperation)draggingSession:(NSDraggingSession *)session sourceOperationMaskForDraggingContext:(NSDraggingContext)context {
    return NSDragOperationCopy | NSDragOperationLink | NSDragOperationGeneric;
}
@end

// A drawn cross, the way the reading panel draws its controls: no symbol font.
@interface RDXAccessClose : NSButton
@property BOOL pointerInside;
@property NSTrackingArea *hoverArea;
@end
@implementation RDXAccessClose
- (BOOL)acceptsFirstMouse:(NSEvent *)event { return YES; }
- (void)updateTrackingAreas {
    if (self.hoverArea) [self removeTrackingArea:self.hoverArea];
    [super updateTrackingAreas];
    self.hoverArea = [[NSTrackingArea alloc] initWithRect:NSZeroRect
        options:NSTrackingMouseEnteredAndExited | NSTrackingActiveAlways | NSTrackingInVisibleRect
        owner:self userInfo:nil];
    [self addTrackingArea:self.hoverArea];
}
- (void)mouseEntered:(NSEvent *)event { self.pointerInside = YES; self.needsDisplay = YES; }
- (void)mouseExited:(NSEvent *)event { self.pointerInside = NO; self.needsDisplay = YES; }
- (void)drawRect:(NSRect)dirty {
    if (self.pointerInside || self.highlighted) {
        [[NSColor.labelColor colorWithAlphaComponent:self.highlighted ? 0.20 : 0.10] setFill];
        [[NSBezierPath bezierPathWithOvalInRect:NSInsetRect(self.bounds, 1, 1)] fill];
    }
    NSRect mark = NSInsetRect(self.bounds, 8, 8);
    NSBezierPath *cross = [NSBezierPath bezierPath];
    cross.lineWidth = 1.5;
    cross.lineCapStyle = NSLineCapStyleRound;
    [cross moveToPoint:NSMakePoint(NSMinX(mark), NSMinY(mark))];
    [cross lineToPoint:NSMakePoint(NSMaxX(mark), NSMaxY(mark))];
    [cross moveToPoint:NSMakePoint(NSMinX(mark), NSMaxY(mark))];
    [cross lineToPoint:NSMakePoint(NSMaxX(mark), NSMinY(mark))];
    [NSColor.secondaryLabelColor setStroke];
    [cross stroke];
}
@end

@interface RDXAccessController : NSObject
@property RDXAccessPanel *panel;
@property RDXAccessDragView *drag;
@property NSTextField *line;
@property RDXAccessClose *close;
@property NSTimer *follow;
@property NSTimer *expiry;
@property BOOL seen;
@end

static RDXAccessController *controller;

@implementation RDXAccessController
- (void)makePanel {
    if (self.panel) return;
    NSRect frame = NSMakeRect(0, 0, helperWidth, helperHeight);
    self.panel = [[RDXAccessPanel alloc] initWithContentRect:frame
        styleMask:NSWindowStyleMaskBorderless | NSWindowStyleMaskNonactivatingPanel
        backing:NSBackingStoreBuffered defer:NO];
    self.panel.level = NSFloatingWindowLevel;
    self.panel.collectionBehavior = NSWindowCollectionBehaviorCanJoinAllSpaces | NSWindowCollectionBehaviorFullScreenAuxiliary;
    self.panel.hidesOnDeactivate = NO;
    self.panel.releasedWhenClosed = NO;
    self.panel.opaque = NO;
    self.panel.backgroundColor = NSColor.clearColor;
    self.panel.hasShadow = YES;
    NSVisualEffectView *background = [[NSVisualEffectView alloc] initWithFrame:frame];
    background.material = NSVisualEffectMaterialPopover;
    background.blendingMode = NSVisualEffectBlendingModeBehindWindow;
    background.state = NSVisualEffectStateActive;
    background.wantsLayer = YES;
    background.layer.cornerRadius = helperRadius;
    background.layer.masksToBounds = YES;
    self.panel.contentView = background;
    self.drag = [[RDXAccessDragView alloc] initWithFrame:NSMakeRect(14, 14, 48, 48)];
    [background addSubview:self.drag];
    self.line = [NSTextField wrappingLabelWithString:@""];
    self.line.font = [NSFont systemFontOfSize:12 weight:NSFontWeightMedium];
    self.line.textColor = NSColor.labelColor;
    self.line.maximumNumberOfLines = 3;
    self.line.selectable = NO;
    [background addSubview:self.line];
    self.close = [[RDXAccessClose alloc] initWithFrame:NSMakeRect(helperWidth - 30, helperHeight - 30, 24, 24)];
    self.close.bordered = NO;
    self.close.focusRingType = NSFocusRingTypeNone;
    self.close.target = self;
    self.close.action = @selector(dismiss:);
    [background addSubview:self.close];
}
- (void)dismiss:(id)sender { [self hide]; }
- (void)configure:(NSString *)label close:(NSString *)closeLabel bundle:(NSString *)bundlePath {
    [self makePanel];
    NSImage *icon = [NSWorkspace.sharedWorkspace iconForFile:bundlePath];
    icon.size = NSMakeSize(48, 48);
    self.drag.icon = icon;
    self.drag.url = [NSURL fileURLWithPath:bundlePath];
    self.drag.needsDisplay = YES;
    [self.drag setAccessibilityLabel:label];
    self.line.stringValue = label;
    CGFloat textWidth = helperWidth - 70 - 34;
    CGFloat textHeight = fmin(helperHeight - 16, ceil([self.line.cell cellSizeForBounds:NSMakeRect(0, 0, textWidth, 1000)].height));
    self.line.frame = NSMakeRect(70, (helperHeight - textHeight) / 2, textWidth, textHeight);
    self.close.toolTip = closeLabel;
    [self.close setAccessibilityLabel:closeLabel];
}
- (NSScreen *)screenForPoint:(NSPoint)point {
    for (NSScreen *screen in NSScreen.screens) if (NSPointInRect(point, screen.frame)) return screen;
    return NSScreen.mainScreen ?: NSScreen.screens.firstObject;
}
- (void)placeBeside:(CGRect)settings {
    NSScreen *primary = NSScreen.screens.firstObject;
    if (!primary) return;
    double primaryHeight = primary.frame.size.height;
    NSPoint middle = NSMakePoint(CGRectGetMidX(settings), primaryHeight - CGRectGetMidY(settings));
    NSRect room = [self screenForPoint:middle].visibleFrame;
    double x = 0, y = 0;
    RDXAccessHelperPlacement(settings.origin.x, settings.origin.y, settings.size.width, settings.size.height, primaryHeight,
        room.origin.x, room.origin.y, room.size.width, room.size.height, helperWidth, helperHeight, &x, &y);
    NSPoint origin = self.panel.frame.origin;
    if (fabs(origin.x - x) > 0.5 || fabs(origin.y - y) > 0.5) [self.panel setFrameOrigin:NSMakePoint(x, y)];
}
- (void)placeAtBottom {
    NSRect room = [self screenForPoint:NSEvent.mouseLocation].visibleFrame;
    [self.panel setFrameOrigin:NSMakePoint(NSMidX(room) - helperWidth / 2, NSMinY(room) + 24)];
}
- (void)tick:(NSTimer *)timer {
    CGRect frame;
    BOOL running = NO;
    if (settingsWindow(&frame, &running)) {
        self.seen = YES;
        [self placeBeside:frame];
    } else if (self.seen && !running) {
        // Settings quit. A minimised window, or one on another Space, is
        // off-screen too but still open: the helper stays where it was.
        [self hide];
    }
}
- (void)show {
    self.seen = NO;
    [self.follow invalidate];
    [self.expiry invalidate];
    CGRect frame;
    BOOL running = NO;
    if (settingsWindow(&frame, &running)) { self.seen = YES; [self placeBeside:frame]; }
    else [self placeAtBottom];
    [self.panel orderFrontRegardless]; // Never activates the app or takes key.
    self.follow = [NSTimer timerWithTimeInterval:followInterval target:self selector:@selector(tick:) userInfo:nil repeats:YES];
    [NSRunLoop.mainRunLoop addTimer:self.follow forMode:NSRunLoopCommonModes];
    self.expiry = [NSTimer timerWithTimeInterval:helperLifetime target:self selector:@selector(dismiss:) userInfo:nil repeats:NO];
    [NSRunLoop.mainRunLoop addTimer:self.expiry forMode:NSRunLoopCommonModes];
}
- (void)hide {
    [self.follow invalidate]; self.follow = nil;
    [self.expiry invalidate]; self.expiry = nil;
    [self.panel orderOut:nil];
}
@end

static void onMain(dispatch_block_t work) {
    if (NSThread.isMainThread) work(); else dispatch_async(dispatch_get_main_queue(), work);
}

void RDXAccessHelperShow(const char *label, const char *closeLabel, const char *bundlePath) {
    NSString *line = [NSString stringWithUTF8String:label ?: ""];
    NSString *close = [NSString stringWithUTF8String:closeLabel ?: ""];
    NSString *bundle = [NSString stringWithUTF8String:bundlePath ?: ""];
    if (bundle.length == 0) return;
    onMain(^{
        if (!controller) controller = [RDXAccessController new];
        [controller configure:line close:close bundle:bundle];
        [controller show];
    });
}

void RDXAccessHelperHide(void) {
    onMain(^{ [controller hide]; });
}
