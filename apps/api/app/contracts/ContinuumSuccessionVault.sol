// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/**
 * @title ContinuumSuccessionVault
 * @notice Referencia auditavel de contrato de ancoragem sucessoria multi-ativo.
 *         Privacidade por design (LGPD): nenhum nome, CPF, documento ou valor em claro
 *         e gravado on-chain — apenas compromissos criptograficos (Merkle Root e hashes).
 * @dev Ambiente de demonstracao (Continuum Testnet). Sem custodia real ou efeitos juridicos.
 */
contract ContinuumSuccessionVault {
    address public immutable institutionOrchestrator;
    uint8 public constant GUARDIAN_THRESHOLD = 2;

    bytes32 public planMerkleRoot;
    bytes32 public legalCorpusRoot;
    bytes32 public evidenceBundleHash;

    uint256 public planVersion;
    uint256 public registeredAssetCount;
    uint8 public guardianApprovalsCount;

    bool public legitimaCompliant;
    bool public evidenceSealed;
    bool public disputed;
    bool public executed;

    mapping(address => bool) public isGuardian;
    mapping(address => bool) public guardianApproved;

    event PlanSealed(
        uint256 indexed version,
        bytes32 indexed merkleRoot,
        bytes32 legalCorpusRoot,
        uint256 assetCount,
        bool legitimaCompliant
    );
    event InstitutionalAttestationRecorded(bytes32 indexed evidenceBundleHash, bool legitimaCompliant);
    event GuardianConfirmed(address indexed guardian, uint8 totalApprovals);
    event DisputeRaised(string reasonCode);
    event SuccessionExecuted(bytes32 indexed merkleRoot, uint256 assetCount, uint256 executedAt);

    modifier onlyOrchestrator() {
        require(msg.sender == institutionOrchestrator, "ONLY_ORCHESTRATOR");
        _;
    }

    constructor(address[3] memory initialGuardians, bytes32 initialLegalCorpusRoot) {
        institutionOrchestrator = msg.sender;
        legalCorpusRoot = initialLegalCorpusRoot;
        for (uint256 i = 0; i < 3; i++) {
            require(initialGuardians[i] != address(0), "INVALID_GUARDIAN");
            require(!isGuardian[initialGuardians[i]], "DUPLICATE_GUARDIAN");
            isGuardian[initialGuardians[i]] = true;
        }
    }

    function sealPlan(
        bytes32 merkleRoot,
        bytes32 legalRoot,
        uint256 assetCount,
        bool isLegitimaCompliant
    ) external onlyOrchestrator {
        require(!executed, "ALREADY_EXECUTED");
        require(merkleRoot != bytes32(0), "EMPTY_MERKLE_ROOT");
        require(assetCount > 0, "NO_ASSETS_REGISTERED");

        planVersion += 1;
        planMerkleRoot = merkleRoot;
        legalCorpusRoot = legalRoot;
        registeredAssetCount = assetCount;
        legitimaCompliant = isLegitimaCompliant;

        emit PlanSealed(planVersion, merkleRoot, legalRoot, assetCount, isLegitimaCompliant);
    }

    function recordInstitutionalAttestation(
        bytes32 bundleHash,
        bool isLegitimaCompliant
    ) external onlyOrchestrator {
        require(!executed, "ALREADY_EXECUTED");
        require(bundleHash != bytes32(0), "EMPTY_EVIDENCE_HASH");
        evidenceBundleHash = bundleHash;
        evidenceSealed = true;
        legitimaCompliant = isLegitimaCompliant;
        emit InstitutionalAttestationRecorded(bundleHash, isLegitimaCompliant);
    }

    function confirmGuardian() external {
        require(!executed, "ALREADY_EXECUTED");
        require(!disputed, "CASE_DISPUTED");
        require(isGuardian[msg.sender], "NOT_A_GUARDIAN");
        require(!guardianApproved[msg.sender], "GUARDIAN_ALREADY_CONFIRMED");

        guardianApproved[msg.sender] = true;
        guardianApprovalsCount += 1;
        emit GuardianConfirmed(msg.sender, guardianApprovalsCount);
    }

    function raiseDispute(string calldata reasonCode) external onlyOrchestrator {
        require(!executed, "ALREADY_EXECUTED");
        disputed = true;
        emit DisputeRaised(reasonCode);
    }

    function verifyAssetLeaf(bytes32 leaf, bytes32[] calldata proof) external view returns (bool) {
        bytes32 computed = leaf;
        for (uint256 i = 0; i < proof.length; i++) {
            bytes32 sibling = proof[i];
            computed = computed <= sibling
                ? sha256(abi.encodePacked(computed, sibling))
                : sha256(abi.encodePacked(sibling, computed));
        }
        return computed == planMerkleRoot;
    }

    function executeSuccession() external onlyOrchestrator {
        require(!executed, "ALREADY_EXECUTED");
        require(!disputed, "CASE_DISPUTED");
        require(planMerkleRoot != bytes32(0), "PLAN_NOT_SEALED");
        require(registeredAssetCount > 0, "NO_ASSETS_REGISTERED");
        require(evidenceSealed, "EVIDENCE_NOT_SEALED");
        require(legitimaCompliant, "LEGITIMA_VIOLATED");
        require(guardianApprovalsCount >= GUARDIAN_THRESHOLD, "QUORUM_NOT_REACHED");

        executed = true;
        emit SuccessionExecuted(planMerkleRoot, registeredAssetCount, block.timestamp);
    }
}
