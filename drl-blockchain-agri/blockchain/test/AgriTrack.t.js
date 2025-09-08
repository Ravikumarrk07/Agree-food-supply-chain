const { expect } = require("chai");

describe("AgriTrack", function () {
  it("should create and read a batch", async function () {
    const AgriTrack = await ethers.getContractFactory("AgriTrack");
    const contract = await AgriTrack.deploy();
    await contract.deployed();
    await contract.createBatch("TEST1");
    const b = await contract.getBatch("TEST1");
    expect(b.id).to.equal("TEST1");
  });
});
