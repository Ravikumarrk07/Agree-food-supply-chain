const hre = require("hardhat");

async function main() {
  const AgriTrack = await hre.ethers.getContractFactory("AgriTrack");
  const contract = await AgriTrack.deploy();
  await contract.deployed();
  console.log("AgriTrack deployed to:", contract.address);

  // create a demo batch for quick testing
  const [owner] = await hre.ethers.getSigners();
  await contract.connect(owner).createBatch("BATCH-DEMO");
  console.log("Created demo batch: BATCH-DEMO");
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
