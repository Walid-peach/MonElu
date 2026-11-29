import Foundation
@testable import MonEluFeatures
import Testing

private struct SeededGenerator: RandomNumberGenerator {
    var state: UInt64

    init(seed: Int) { state = UInt64(seed) &+ 0x9E37_79B9_7F4A_7C15 }

    mutating func next() -> UInt64 {
        state &+= 0x9E37_79B9_7F4A_7C15
        var z = state
        z = (z ^ (z >> 30)) &* 0xBF58_476D_1CE4_E5B9
        z = (z ^ (z >> 27)) &* 0x94D0_49BB_1331_11EB
        return z ^ (z >> 31)
    }
}

struct NarrowSpacePropertyTests {
    private static let thin: Set<Character> = ["\u{202F}", "\u{2009}"]
    private static let alphabet: [Character] = ["1", "2", "7", "0", "/", "h", "b", "i", "s", ":", " ", "\u{202F}", "\u{2009}"]

    @Test(arguments: 0..<200)
    func noNarrowSpaceSurvivesAndNothingElseChanges(seed: Int) {
        var rng = SeededGenerator(seed: seed)
        let length = Int.random(in: 0...24, using: &rng)
        let input = String((0..<length).map { _ in Self.alphabet.randomElement(using: &rng)! })

        let output = MarkdownBlock.normalizingSpaces(input)

        #expect(!output.contains(where: { Self.thin.contains($0) }), "seed \(seed): \(input.debugDescription)")
        #expect(
            output.filter { $0 != "\u{00A0}" } == input.filter { !Self.thin.contains($0) },
            "seed \(seed): \(input.debugDescription)"
        )
        #expect(
            output.range(of: #"\d\u{00A0}+/|/\u{00A0}+\d"#, options: .regularExpression) == nil,
            "seed \(seed): \(input.debugDescription)"
        )
    }
}
