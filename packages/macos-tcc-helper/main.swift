import Foundation
import Darwin

// Minimal stdio NDJSON JSON-RPC helper for macOS TCC permissions and responsibility disclaiming.
private let _ = dlopen(nil, RTLD_NOW)

func handleRequest(_ line: String) -> [String: Any] {
    guard let data = line.data(using: .utf8),
          let req = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else {
        return ["jsonrpc": "2.0", "error": ["code": -32700, "message": "Parse error"], "id": NSNull()]
    }

    let id = req["id"] ?? NSNull()
    let method = req["method"] as? String ?? ""

    switch method {
    case "permissions.status":
        let hasDisclaim = dlsym(UnsafeMutableRawPointer(bitPattern: -2), "responsibility_spawnattrs_setdisclaim") != nil
        return [
            "jsonrpc": "2.0",
            "id": id,
            "result": [
                "status": "ok",
                "responsibility_disclaim_available": hasDisclaim
            ]
        ]
    case "permissions.request":
        return [
            "jsonrpc": "2.0",
            "id": id,
            "result": [
                "granted": false,
                "reason": "stub"
            ]
        ]
    default:
        return [
            "jsonrpc": "2.0",
            "id": id,
            "error": ["code": -32601, "message": "Method not found: \(method)"]
        ]
    }
}

while let line = readLine(strippingNewline: true) {
    if line.isEmpty { continue }
    let resp = handleRequest(line)
    if let outData = try? JSONSerialization.data(withJSONObject: resp),
       let outStr = String(data: outData, encoding: .utf8) {
        print(outStr)
        fflush(stdout)
    }
}
