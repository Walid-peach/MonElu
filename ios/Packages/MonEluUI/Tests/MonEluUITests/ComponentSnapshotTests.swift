import MonEluCore
import MonEluUI
import SnapshotTesting
import SwiftUI
import Testing

/// Every shared component, in light and dark, at the default text size and at
/// an accessibility size (#447, ADR-041 §8). The reference images in
/// `__Snapshots__/` are what a reviewer who does not read Swift looks at.
///
/// A missing reference is recorded and the test fails once; commit the image
/// and re-run. A mismatch writes the failing and reference images to
/// `SNAPSHOT_ARTIFACTS` (the temporary directory by default).
@MainActor
@Suite(.snapshots(record: .missing))
struct ComponentSnapshotTests {
    struct Variant: CustomTestStringConvertible, Sendable {
        let name: String
        let style: UIUserInterfaceStyle
        let size: UIContentSizeCategory

        var testDescription: String { name }
    }

    nonisolated static let variants = [
        Variant(name: "light", style: .light, size: .large),
        Variant(name: "dark", style: .dark, size: .large),
        Variant(name: "light-ax", style: .light, size: .accessibilityExtraLarge),
        Variant(name: "dark-ax", style: .dark, size: .accessibilityExtraLarge),
    ]

    init() {
        Typography.registerFonts()
    }

    /// The tab bar with the raised 2027 button, selected and not (#718).
    @Test(arguments: variants)
    func tabBarWithElectionSelected(_ variant: Variant) {
        check(MonEluTabBar(selection: .constant(.election)).padding(.top, 36), variant)
    }

    @Test(arguments: variants)
    func tabBarWithHomeSelected(_ variant: Variant) {
        check(MonEluTabBar(selection: .constant(.home)).padding(.top, 36), variant)
    }

    @Test(arguments: variants)
    func voteResultBadge(_ variant: Variant) {
        check(HStack(spacing: 8) {
            VoteResultBadge(result: "adopté")
            VoteResultBadge(result: "rejeté")
            VoteResultBadge(result: "retiré")
        }, variant)
    }

    @Test(arguments: variants)
    func votePositionBadge(_ variant: Variant) {
        check(HStack(spacing: 8) {
            VotePositionBadge(position: "pour")
            VotePositionBadge(position: "contre")
            VotePositionBadge(position: "abstention")
            VotePositionBadge(position: "nonVotant")
        }, variant)
    }

    @Test(arguments: variants)
    func card(_ variant: Variant) {
        check(Card {
            VStack(alignment: .leading, spacing: 8) {
                Text("Projet de loi de finances pour 2026")
                    .font(.headline)
                    .foregroundStyle(Palette.textPrimary)
                Text("Scrutin public du 21 juillet 2026")
                    .font(.subheadline)
                    .foregroundStyle(Palette.textSecondary)
                VoteResultBadge(result: "adopté")
            }
        }, variant)
    }

    @Test(arguments: variants)
    func sectionHeader(_ variant: Variant) {
        check(SectionHeader("Derniers scrutins", subtitle: "Les votes de la semaine à l'Assemblée"), variant)
    }

    @Test(arguments: variants)
    func sectionHeaderWithAction(_ variant: Variant) {
        check(SectionHeader("Votes récents", actionTitle: "Tout voir") {}, variant)
    }

    /// Compact (a list row) and large (a vote's page), with a sliver of an
    /// abstention, non-votants, and an empty tally.
    @Test(arguments: variants)
    func voteSplitBar(_ variant: Variant) {
        check(VStack(spacing: 16) {
            VoteSplitBar(pour: 80, contre: 24, abstention: 24)
            VoteSplitBar(pour: 77, contre: 86, abstention: 1)
            VoteSplitBar(pour: 24, contre: 0, abstention: 0, nonVotant: 1)
            VoteSplitBar(pour: 0, contre: 0, abstention: 0)
            VoteSplitBar(pour: 80, contre: 24, abstention: 24, size: .large)
        }, variant)
    }

    /// Three up, as on a profile; stacked at the accessibility sizes.
    @Test(arguments: variants)
    func statTile(_ variant: Variant) {
        check(StatTileGrid {
            StatTile(value: "92 %", label: "Scrutins solennels", detail: "46 sur 50")
            StatTile(value: "39,6 %", label: "Présence aux scrutins", detail: "Tous scrutins")
            StatTile(value: "98,4 %", label: "Fidélité au groupe")
        }, variant)
    }

    /// Every colored group, the neutral pair, and a full label.
    /// A card of badges, chips and a split bar under `.skeleton()`: text
    /// turns to blocks and every coloured fill to the neutral track (#697).
    @Test(arguments: variants)
    func skeleton(_ variant: Variant) {
        check(Card {
            VStack(alignment: .leading, spacing: 8) {
                HStack(spacing: 8) {
                    VoteResultBadge(result: "adopté")
                    PartyChip(short: "LFI")
                    Text("Économie").font(.footnote).foregroundStyle(Palette.textSecondary)
                }
                Text("Projet de loi de finances pour 2026, ensemble du texte")
                    .font(.subheadline)
                    .foregroundStyle(Palette.textPrimary)
                VoteSplitBar(pour: 80, contre: 24, abstention: 24)
            }
        }
        .skeleton(), variant)
    }

    @Test(arguments: variants)
    func partyChip(_ variant: Variant) {
        check(VStack(alignment: .leading, spacing: 8) {
            HStack(spacing: 6) {
                ForEach(["RN", "EPR", "LFI", "SOC", "DR", "ECS"], id: \.self) { PartyChip(short: $0) }
            }
            HStack(spacing: 6) {
                ForEach(["DEM", "HOR", "LIOT", "UDR", "GDR", "NI"], id: \.self) { PartyChip(short: $0) }
            }
            PartyChip("La France insoumise - NFP", short: "LFI")
        }, variant)
    }

    @Test(arguments: variants)
    func filterChipRow(_ variant: Variant) {
        check(FilterChipRow([
            FilterChip(id: "all", title: "Tous", isSelected: true),
            FilterChip(id: "adopted", title: "Adoptés", isSelected: false),
            FilterChip(id: "rejected", title: "Rejetés", isSelected: false),
            FilterChip(id: "theme", title: "Thème", isSelected: false, opensSheet: true),
        ], inset: 0) { _ in }, variant)
    }

    @Test(arguments: variants)
    func loadingState(_ variant: Variant) {
        check(LoadingStateView().frame(height: 160), variant)
    }

    @Test(arguments: variants)
    func emptyState(_ variant: Variant) {
        check(EmptyStateView(title: "Aucun scrutin", message: "Aucun vote ne correspond à cette recherche.", systemImage: "magnifyingglass"), variant)
    }

    @Test(arguments: variants)
    func offlineState(_ variant: Variant) {
        check(FailureStateView(failure: .offline) {}, variant)
    }

    @Test(arguments: variants)
    func errorState(_ variant: Variant) {
        check(FailureStateView(failure: .server) {}, variant)
    }

    @Test(arguments: variants)
    func refreshFailureBanner(_ variant: Variant) {
        check(RefreshFailureBanner(failure: .offline), variant)
    }

    @Test(arguments: variants)
    func storedPageBanner(_ variant: Variant) {
        check(
            RefreshFailureBanner(
                failure: .offline, updatedAt: Date(timeIntervalSince1970: 1_797_599_400),
                missingSections: ["alignement", "votes récents"]
            ),
            variant
        )
    }

    /// Initials only: a snapshot never reaches the network, which is also
    /// what a missing or failing photo shows.
    @Test(arguments: variants)
    func deputyPortrait(_ variant: Variant) {
        check(HStack(spacing: 12) {
            DeputyPortrait(name: "Audrey Abadie-Amiel", url: nil)
            DeputyPortrait(name: "Yaël Braun-Pivet", url: nil, size: 88)
        }, variant)
    }

    /// Boxed, with a code span set in the body font, not monospace (#516).
    @Test(arguments: variants)
    func caveatNote(_ variant: Variant) {
        check(
            CaveatNote("Un député `nonVotant` était présent mais n'a pas voté ; ce n'est pas une **abstention**."),
            variant
        )
    }

    @Test(arguments: variants)
    func hemicycleChart(_ variant: Variant) {
        // 180 deputies across the chamber, positions cycling by group.
        let groups = ["LFI", "GDR", "ECS", "SOC", "LIOT", "DEM", "EPR", "HOR", "DR", "UDR", "RN", nil]
        let positions = ["contre", "contre", "contre", "abstention", "nonVotant", "pour", "pour", "pour", "pour", "contre", "pour", "nonVotant"]
        let deputies = (0..<180).map { i in
            Hemicycle.Deputy(id: "PA\(i)", name: "Député \(1000 + i)", group: groups[i % 12], position: positions[i % 12])
        }
        check(HemicycleChart(deputies: deputies), variant)
    }

    /// A short label, one long enough to wrap at an accessibility size, a
    /// disabled one, and the compact one that sits beside a field.
    @Test(arguments: variants)
    func primaryButton(_ variant: Variant) {
        check(VStack(spacing: Spacing.s) {
            Button("Commencer le quiz") {}
            Button("Suivre Marie-Christine Dalloz-Verdier") {}
            Button("Création du lien…") {}.disabled(true)
            Button("Rechercher") {}.buttonStyle(PrimaryButtonStyle(fullWidth: false))
        }
        .buttonStyle(.monEluPrimary), variant)
    }

    /// Three rows of a card, separated the way every row list in the app is.
    @Test(arguments: variants)
    func cardRowDivider(_ variant: Variant) {
        check(Card(padding: 0) {
            VStack(alignment: .leading, spacing: 0) {
                ForEach(Array(["Tous les départements", "Groupes politiques", "Thèmes"].enumerated()), id: \.offset) { index, title in
                    if index > 0 { CardRowDivider() }
                    Text(title)
                        .foregroundStyle(Palette.textPrimary)
                        .padding(Spacing.m)
                }
            }
        }, variant)
    }

    private func check<V: View>(_ view: V, _ variant: Variant, testName: String = #function) {
        let framed = view
            .padding(16)
            .frame(width: 390, alignment: .leading)
            .background(Palette.pageBackground)
            .environment(\.colorScheme, variant.style == .dark ? .dark : .light)
            .environment(\.dynamicTypeSize, DynamicTypeSize(variant.size) ?? .large)
        let traits = UITraitCollection { traits in
            traits.userInterfaceStyle = variant.style
            traits.preferredContentSizeCategory = variant.size
        }
        assertSnapshot(
            of: framed,
            as: .image(precision: 0.995, perceptualPrecision: 0.98, layout: .sizeThatFits, traits: traits),
            named: variant.name,
            testName: String(testName.prefix { $0 != "(" })
        )
    }
}
