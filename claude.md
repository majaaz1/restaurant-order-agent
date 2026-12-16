I am building a restaurant order managament ai agent system using langgraph.



I will explai you very clearly what i want and what is the architecture. i will also explain you the nodes the state and the edges.

In the end i will give you test cases to simulate and to tell me whether they pass or not.



The rough plan is:

There will be a user. when the code runs the user will give an order. this will be takesn as an input which i will type

This order should go to the llm. The order as of now should contain dish and the required quantity.

for simplicity purpse for now we will limit the ordert to one particular dish and whatever quantity the user wants.

the llm will have to exrtact the order name and the quasntuty from the user input.

if the user input is unrelated to food ordering, the llm should not process that and tell the user the same thing that is ian ai agaent

oof food ordering and not a generla purpose llm.



Once the llm has order dish and quantuty

it will send that to a node caLLED order\_confirm

The rtask of this order conform is to look at the menu (i will tell ypu the menu later in this prompt).

The\\n this node will decide one of 3 case

the order is available 

the order is partially available m,eans quantuty is not suficient

the order is not available at all (dish being not i the menu or 0 quantity avilable)

it will put this in the status of the state (I will tell u the exact content of the langraph state as well)



Once the llm recievedd this

if the status is confiormed (full available) it should call another node called cook.

if the staus is partail or not available it should again prompty the user to decide

the user can either place a new order or can cionform if he wants to go ahead with the3 partial order



This order reties will be limited to 3 attempts menaing if after 3 attempt the user is not saidfied the system will come the the END node



Now wqhen the cook node is called

&#x20;there can be  2 casea

&#x20;eithet eh cook is done then the stasus will beREady

&#x20;and if the cook faikls( we can use a prob function). give 40% chanes of fail and 60 % chance of success



&#x20;if the cook fails there shgould be 1 more attempt allowed for cook to suceed. if the cook fails even after these

&#x20;then the llm should issue a aplogy to the user and come to END state



&#x20;if the cpook suuceeds, the status will be REAADY

&#x20;and the next node will be called which is serve

&#x20;simialr to cook this also has 2 cases

&#x20;servre pass or serve fail

&#x20;this also has 2 retry attempt

&#x20;if the serve fails 2 times then the llm should issue a aplogy to the user and come to END state



&#x20;if the serve suceeds the status should bceomc ocmplete the llm should uissue a message to the user saying your oder is complete

&#x20;if serve fails then cook should becalled one more time to retruy.

&#x20;Note that if cok has exhausted its retrey attempts then it should not cook again and llm should issue an apology and come to end state





&#x20;Now the state of lagragph



&#x20;there shoiuld be a annotated message be llm and user



&#x20;there should be order details

&#x20;dish name as str

&#x20;required quantuty as int

&#x20;available quantity as string

&#x20;order\_conform will write the available quantuty by readibng the menu

&#x20;the llm should get to know the order confrm status by reading the state 

&#x20;if a dish is not avilabel in the mnu then orderconform should write 0 as avail qwuantuty



&#x20;then there should be status

&#x20;each node will update the status as specifed in the above rules

&#x20;then order retry attemps which are 3

&#x20;cook retry attemnpts which are 2

&#x20;serve retry attempts which are 2

&#x20;each time a filure haappend and a node is retrying it should diecreent the couner

&#x20;if any retry counter becomes 0 it means it is over. llm shoukd ubnderattnd whether it has to give a retry or issue apology by reading this vcounter

&#x20;in the end thre shoul be final; result whehter the orede was completed or not.









&#x20;Wreite the code and ask if there are any open questions from your side then ask

&#x20;i will give you some test scenaiors to test later on

&#x20;

&#x20;TC1

&#x20;a user aska unrealted question

&#x20;then he palces a order which is partial

&#x20;then he rejects the partial and wants to order again

&#x20;again he ordes a dish which is not avilabl

&#x20;expected. END due to order retry



&#x20;TC2

&#x20;user places a order which can be availeble

&#x20;cook makes it fails once

&#x20;cooks again cucess

&#x20;serve fails once

&#x20;cook retries success

&#x20;serve does success

&#x20;overall success



&#x20;TC3

&#x20;user orders partal

&#x20;doesn not want partial 

&#x20;orders again fuylly available

&#x20;cooks kakes it fails

&#x20;makes again success

&#x20;serve fails

&#x20;cook retries success

&#x20;serve fails again

&#x20;cook does not retry ue to cook retru exhaist

&#x20;overall FAIl

