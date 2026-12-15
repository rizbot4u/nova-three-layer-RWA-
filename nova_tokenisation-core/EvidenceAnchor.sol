// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

contract EvidenceAnchor {
    mapping(bytes32 => string) public evidenceHashes;
    event EvidenceAnchored(bytes32 indexed correlationId, string evidenceHash, uint256 timestamp);

    function anchorEvidence(bytes32 correlationId, string memory evidenceHash) external {
        evidenceHashes[correlationId] = evidenceHash;
        emit EvidenceAnchored(correlationId, evidenceHash, block.timestamp);
    }

    function getEvidence(bytes32 correlationId) external view returns (string memory) {
        return evidenceHashes[correlationId];
    }
}
