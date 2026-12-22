const { ethers } = require("hardhat");
const fs = require("fs");

async function main() {
  const [owner] = await ethers.getSigners();
  const Registry = await ethers.getContractFactory("DiplomaRegistry");
  const registry = await Registry.deploy(owner.address);
  await registry.waitForDeployment();
  const address = await registry.getAddress();
  console.log("DiplomaRegistry déployé à :", address);
  fs.writeFileSync("deployment.json", JSON.stringify({ address }, null, 2));
}
main().catch((e) => { console.error(e); process.exitCode = 1; });