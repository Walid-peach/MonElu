import ProjectDescription

// The Xcode project is generated from this file by `make ios-generate` and is
// git-ignored (ADR-041). Change the app's structure here, never in Xcode.

let packageNames = ["MonEluAPI", "MonEluCore", "MonEluUI", "MonEluFeatures", "MonEluAccount"]

let swiftSettings: SettingsDictionary = [
    "SWIFT_VERSION": "6.0",
    "SWIFT_STRICT_CONCURRENCY": "complete",
    "ENABLE_USER_SCRIPT_SANDBOXING": "YES",
]

let checkAPIOrigin = """
[ "${MONELU_REQUIRE_PUBLIC_ORIGIN:-NO}" = "YES" ] || exit 0
origin="${MONELU_API_BASE_URL:-}"
case "$origin" in
    "")
        echo "error: MONELU_API_BASE_URL is empty for $CONFIGURATION: set the public API origin in ios/Configs/Release.xcconfig (#791, #419)."
        exit 1 ;;
    *railway.app*)
        echo "error: a $CONFIGURATION build must not call a Railway host ($origin): a public App Store build talks to the API's own hostname (rule 26)."
        exit 1 ;;
    https://*) exit 0 ;;
    *)
        echo "error: MONELU_API_BASE_URL must be an https origin, got $origin."
        exit 1 ;;
esac
"""

let project = Project(
    name: "MonElu",
    options: .options(
        automaticSchemesOptions: .disabled,
        developmentRegion: "fr"
    ),
    packages: packageNames.map { .package(path: "Packages/\($0)") },
    settings: .settings(
        base: swiftSettings,
        configurations: [
            .debug(name: .debug, xcconfig: "Configs/Debug.xcconfig"),
            .release(name: .release, xcconfig: "Configs/Release.xcconfig"),
        ]
    ),
    targets: [
        .target(
            name: "MonElu",
            destinations: [.iPhone],
            product: .app,
            // Set once the App Store publisher is decided (#431); see Configs/App.xcconfig.
            bundleId: "$(MONELU_BUNDLE_ID)",
            deploymentTargets: .iOS("17.0"),
            infoPlist: .extendingDefault(with: [
                "CFBundleDisplayName": "MonÉlu",
                "CFBundleShortVersionString": "$(MARKETING_VERSION)",
                "CFBundleVersion": "$(CURRENT_PROJECT_VERSION)",
                "MonEluAPIBaseURL": "$(MONELU_API_BASE_URL)",
                "MonEluFallbackOrigins": "$(MONELU_FALLBACK_ORIGINS)",
                "MonEluOriginDiscoveryURL": "$(MONELU_ORIGIN_DISCOVERY_URL)",
                "UILaunchScreen": [:],
                // monelu://deputes/<id> and monelu://votes/<id> open a screen
                // (AppRoute); universal links will reuse the same parser.
                "CFBundleURLTypes": [
                    [
                        "CFBundleURLName": "$(MONELU_BUNDLE_ID)",
                        "CFBundleURLSchemes": ["monelu"],
                    ],
                ],
                "UISupportedInterfaceOrientations": ["UIInterfaceOrientationPortrait"],
                // Only HTTPS through Apple's system, which is exempt: no export
                // compliance question on every upload, no ANSSI declaration (#705).
                "ITSAppUsesNonExemptEncryption": false,
            ]),
            sources: ["MonElu/Sources/**"],
            resources: ["MonElu/Resources/**"],
            scripts: [
                .pre(
                    script: checkAPIOrigin,
                    name: "Check the API origin",
                    basedOnDependencyAnalysis: false
                ),
            ],
            dependencies: packageNames.map { .package(product: $0) },
            settings: .settings(base: [
                "ASSETCATALOG_COMPILER_APPICON_NAME": "AppIcon",
            ])
        ),
        .target(
            name: "MonEluTests",
            destinations: [.iPhone],
            product: .unitTests,
            bundleId: "$(MONELU_BUNDLE_ID).tests",
            deploymentTargets: .iOS("17.0"),
            infoPlist: .default,
            sources: ["MonElu/Tests/**"],
            dependencies: [.target(name: "MonElu")]
        ),
    ],
    schemes: [
        .scheme(
            name: "MonElu",
            shared: true,
            buildAction: .buildAction(targets: ["MonElu"]),
            testAction: .targets(["MonEluTests"]),
            runAction: .runAction(executable: "MonElu")
        ),
    ]
)
