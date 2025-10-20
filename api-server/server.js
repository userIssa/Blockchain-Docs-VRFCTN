const express = require("express");
const bodyParser = require("body-parser");
const cors = require("cors");
const { Gateway, Wallets } = require("fabric-network");
const fs = require("fs");
const path = require("path");

const app = express();
app.use(cors());
app.use(bodyParser.json());

const ccpPath = path.resolve(__dirname, "connection-org1.json");
const ccp = JSON.parse(fs.readFileSync(ccpPath, "utf8"));

async function getContract() {
  const walletPath = path.join(__dirname, "wallet");
  const wallet = await Wallets.newFileSystemWallet(walletPath);

  const user = "appUser";
  const identity = await wallet.get(user);
  if (!identity) {
    throw new Error(`Identity ${user} not found in wallet`);
  }

  const gateway = new Gateway();
  await gateway.connect(ccp, {
    wallet,
    identity: user,
    discovery: { enabled: true, asLocalhost: true },
  });

  const network = await gateway.getNetwork("mychannel");
  const contract = network.getContract("idcc");
  return { contract, gateway };
}

// ✅ Query all IDs
app.get("/api/ids", async (req, res) => {
  try {
    const { contract, gateway } = await getContract();
    const result = await contract.evaluateTransaction("QueryAllIDs");
    await gateway.disconnect();
    res.json(JSON.parse(result.toString()));
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// ✅ Create a new ID
app.post("/api/ids", async (req, res) => {
  try {
    const { id, name, hash } = req.body;
    const { contract, gateway } = await getContract();
    await contract.submitTransaction("CreateID", id, name, hash);
    await gateway.disconnect();
    res.json({ success: true });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.listen(5000, () => console.log("✅ API server running on http://localhost:5000"));
