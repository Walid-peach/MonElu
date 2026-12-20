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
    private static let nbsp: Character = "\u{00A0}"
    private static let alphabet: [Character] = [
        "1", "2", "7", "0", "/", "h", "b", "i", "s", ":", " ", "\u{00A0}", "\u{202F}", "\u{2009}",
    ]

    private static func expected(_ input: String) -> String {
        let chars = Array(input)
        var output = ""
        var index = 0
        while index < chars.count {
            guard thin.contains(chars[index]) else {
                output.append(chars[index])
                index += 1
                continue
            }
            var end = index
            while end < chars.count, thin.contains(chars[end]) { end += 1 }
            let before = index > 0 ? chars[index - 1] : nil
            let after = end < chars.count ? chars[end] : nil
            let joinsDate = (before?.isNumber == true && after == "/") || (before == "/" && after?.isNumber == true)
            if !joinsDate { output += String(repeating: nbsp, count: end - index) }
            index = end
        }
        return output
    }

    @Test(arguments: 0..<200)
    func narrowSpacesVanishInDatesAndBecomeNoBreakSpacesElsewhere(seed: Int) {
        var rng = SeededGenerator(seed: seed)
        let length = Int.random(in: 0...24, using: &rng)
        let input = String((0..<length).map { _ in Self.alphabet.randomElement(using: &rng)! })

        let output = MarkdownBlock.normalizingSpaces(input)

        #expect(output == Self.expected(input), "seed \(seed): \(input.debugDescription)")
    }
}
