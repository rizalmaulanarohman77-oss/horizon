#import <UIKit/UIKit.h>
#import <Foundation/Foundation.h>

extern void horizon_ios_init_paths(const char *documents_dir, const char *bundle_dir);
extern void horizon_ios_main(void);

int main(int argc, char * argv[]) {
    @autoreleasepool {
        NSArray<NSString *> *paths = NSSearchPathForDirectoriesInDomains(
            NSDocumentDirectory, NSUserDomainMask, YES);
        NSString *docsDir = paths.firstObject ?: NSTemporaryDirectory();
        NSString *bundleDir = [[NSBundle mainBundle] resourcePath] ?: @"";

        horizon_ios_init_paths([docsDir UTF8String], [bundleDir UTF8String]);
        horizon_ios_main();
        return 0;
    }
}
