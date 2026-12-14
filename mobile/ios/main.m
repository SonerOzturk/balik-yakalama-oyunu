#import <UIKit/UIKit.h>
#import <WebKit/WebKit.h>
#ifdef ADS
// Store.swift exports this Objective-C class under a stable name.
@interface Store : NSObject <WKScriptMessageHandler>
@end
#endif

@interface FishingApp : UIResponder <UIApplicationDelegate, WKURLSchemeHandler>
@property (strong, nonatomic) UIWindow *window;
@end

@implementation FishingApp
- (BOOL)application:(UIApplication *)application didFinishLaunchingWithOptions:(NSDictionary *)options {
    self.window = [[UIWindow alloc] initWithFrame:UIScreen.mainScreen.bounds];
    UIViewController *controller = [UIViewController new];
    self.window.rootViewController = controller;
    WKWebViewConfiguration *config = [WKWebViewConfiguration new];
    #ifdef ADS
    Store *store = [Store new];
    [config.userContentController addScriptMessageHandler:store name:@"minik"];
    #endif
    [config setURLSchemeHandler:self forURLScheme:@"minik"];
    WKWebView *game = [[WKWebView alloc] initWithFrame:controller.view.bounds configuration:config];
    game.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
    game.scrollView.bounces = NO;
    game.scrollView.contentInsetAdjustmentBehavior = UIScrollViewContentInsetAdjustmentNever;
    [controller.view addSubview:game];
    [self.window makeKeyAndVisible];
    [game loadRequest:[NSURLRequest requestWithURL:[NSURL URLWithString:@"minik://game/index.html"]]];
    return YES;
}

- (void)webView:(WKWebView *)webView startURLSchemeTask:(id<WKURLSchemeTask>)task {
    NSURL *url = task.request.URL;
    NSString *path = url.path;
    NSString *root = [NSBundle.mainBundle.resourcePath stringByAppendingPathComponent:@"game"];
    NSString *file = [root stringByAppendingPathComponent:path];
    NSData *data = [path.pathComponents containsObject:@".."] ? nil : [NSData dataWithContentsOfFile:file];
    if (!data) {
        [task didFailWithError:[NSError errorWithDomain:@"Game" code:404 userInfo:nil]];
        return;
    }
    NSDictionary *types = @{@"html":@"text/html", @"js":@"application/javascript", @"css":@"text/css",
        @"mp3":@"audio/mpeg", @"glb":@"model/gltf-binary", @"webp":@"image/webp", @"png":@"image/png",
        @"webmanifest":@"application/manifest+json"};
    NSString *type = types[path.pathExtension] ?: @"application/octet-stream";
    NSHTTPURLResponse *response = [[NSHTTPURLResponse alloc] initWithURL:url statusCode:200 HTTPVersion:@"HTTP/1.1"
        headerFields:@{@"Content-Type":type, @"Access-Control-Allow-Origin":@"*"}];
    [task didReceiveResponse:response];
    [task didReceiveData:data];
    [task didFinish];
}

- (void)webView:(WKWebView *)webView stopURLSchemeTask:(id<WKURLSchemeTask>)task {}
@end

int main(int argc, char **argv) {
    @autoreleasepool { return UIApplicationMain(argc, argv, nil, @"FishingApp"); }
}
