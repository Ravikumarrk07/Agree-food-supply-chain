// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

contract AgriTrack {
    struct Batch {
        string id;
        address owner;
        string qualityNote; // last quality note or DRL decision note
        string sensorHash;  // sha256 of latest sensor JSON (off-chain)
        string ipfsCid;     // optional IPFS CID
    }

    mapping(string => Batch) private batches;

    event BatchCreated(string id, address owner);
    event BatchTransferred(string id, address from, address to);
    event QualityUpdated(string id, string note);
    event SensorHashRecorded(string id, string sha256hash, string ipfsCid);

    modifier onlyOwner(string memory id) {
        require(batches[id].owner == msg.sender, "Not batch owner");
        _;
    }

    function createBatch(string memory id) external {
        require(batches[id].owner == address(0), "Batch exists");
        batches[id] = Batch({id: id, owner: msg.sender, qualityNote: "", sensorHash: "", ipfsCid: ""});
        emit BatchCreated(id, msg.sender);
    }

    function transferBatch(string memory id, address to) external onlyOwner(id) {
        address from = batches[id].owner;
        batches[id].owner = to;
        emit BatchTransferred(id, from, to);
    }

    function updateQuality(string memory id, string memory note) external onlyOwner(id) {
        batches[id].qualityNote = note;
        emit QualityUpdated(id, note);
    }

    function recordSensorHash(string memory id, string memory sha256hash, string memory ipfsCid) external {
        batches[id].sensorHash = sha256hash;
        batches[id].ipfsCid = ipfsCid;
        emit SensorHashRecorded(id, sha256hash, ipfsCid);
    }

    function getBatch(string memory id) external view returns (Batch memory) {
        return batches[id];
    }
}
