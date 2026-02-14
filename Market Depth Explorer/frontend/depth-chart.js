class DepthChart {
    constructor(containerId, options = {}) {
        this.container = d3.select(containerId);
        this.margin = options.margin || { top: 20, right: 30, bottom: 40, left: 60 };
        this.width = options.width || 800 - this.margin.left - this.margin.right;
        this.height = options.height || 400 - this.margin.top - this.margin.bottom;
        
        this.svg = this.container.append("svg")
            .attr("width", this.width + this.margin.left + this.margin.right)
            .attr("height", this.height + this.margin.top + this.margin.bottom)
            .append("g")
            .attr("transform", `translate(${this.margin.left},${this.margin.top})`);
        
        // Create scales
        this.xScale = d3.scaleLinear().range([0, this.width]);
        this.yScale = d3.scaleLinear().range([this.height, 0]);
        
        // Create axes
        this.xAxis = d3.axisBottom(this.xScale);
        this.yAxis = d3.axisLeft(this.yScale);
        
        // Add axes to SVG
        this.xAxisGroup = this.svg.append("g")
            .attr("class", "x-axis")
            .attr("transform", `translate(0,${this.height})`);
        
        this.yAxisGroup = this.svg.append("g")
            .attr("class", "y-axis");
        
        // Create area generators
        this.bidArea = d3.area()
            .x(d => this.xScale(d.price))
            .y0(this.height)
            .y1(d => this.yScale(d.cumulativeVolume));
        
        this.askArea = d3.area()
            .x(d => this.xScale(d.price))
            .y0(this.height)
            .y1(d => this.yScale(d.cumulativeVolume));
        
        // Create line generators
        this.bidLine = d3.line()
            .x(d => this.xScale(d.price))
            .y(d => this.yScale(d.cumulativeVolume));
        
        this.askLine = d3.line()
            .x(d => this.xScale(d.price))
            .y(d => this.yScale(d.cumulativeVolume));
        
        // Add gradient definitions
        this.createGradients();
        
        // Add tooltip
        this.tooltip = d3.select("body").append("div")
            .attr("class", "depth-chart-tooltip")
            .style("position", "absolute")
            .style("visibility", "hidden")
            .style("background", "rgba(0, 0, 0, 0.8)")
            .style("color", "white")
            .style("padding", "8px")
            .style("border-radius", "4px")
            .style("font-size", "12px")
            .style("pointer-events", "none");
    }
    
    createGradients() {
        // Bid gradient (green)
        this.svg.append("defs")
            .append("linearGradient")
            .attr("id", "bid-gradient")
            .attr("gradientUnits", "userSpaceOnUse")
            .attr("x1", 0).attr("y1", this.height)
            .attr("x2", 0).attr("y2", 0)
            .selectAll("stop")
            .data([
                { offset: "0%", color: "rgba(34, 197, 94, 0.1)" },
                { offset: "100%", color: "rgba(34, 197, 94, 0.6)" }
            ])
            .enter().append("stop")
            .attr("offset", d => d.offset)
            .attr("stop-color", d => d.color);
        
        // Ask gradient (red)
        this.svg.append("defs")
            .append("linearGradient")
            .attr("id", "ask-gradient")
            .attr("gradientUnits", "userSpaceOnUse")
            .attr("x1", 0).attr("y1", this.height)
            .attr("x2", 0).attr("y2", 0)
            .selectAll("stop")
            .data([
                { offset: "0%", color: "rgba(239, 68, 68, 0.1)" },
                { offset: "100%", color: "rgba(239, 68, 68, 0.6)" }
            ])
            .enter().append("stop")
            .attr("offset", d => d.offset)
            .attr("stop-color", d => d.color);
    }
    
    render(orderBookData) {
        if (!orderBookData || !orderBookData.bids || !orderBookData.asks) {
            this.clear();
            return;
        }
        
        // Process data
        const bidData = this.processBidData(orderBookData.bids);
        const askData = this.processAskData(orderBookData.asks);
        
        // Update scales
        const allPrices = [...bidData.map(d => d.price), ...askData.map(d => d.price)];
        const allVolumes = [...bidData.map(d => d.cumulativeVolume), ...askData.map(d => d.cumulativeVolume)];
        
        this.xScale.domain(d3.extent(allPrices));
        this.yScale.domain([0, d3.max(allVolumes)]);
        
        // Update axes
        this.xAxisGroup.transition().duration(300).call(this.xAxis);
        this.yAxisGroup.transition().duration(300).call(this.yAxis);
        
        // Clear previous chart
        this.svg.selectAll(".depth-area").remove();
        this.svg.selectAll(".depth-line").remove();
        
        // Draw bid area
        this.svg.append("path")
            .datum(bidData)
            .attr("class", "depth-area bid-area")
            .attr("d", this.bidArea)
            .attr("fill", "url(#bid-gradient)")
            .attr("opacity", 0.8);
        
        // Draw ask area
        this.svg.append("path")
            .datum(askData)
            .attr("class", "depth-area ask-area")
            .attr("d", this.askArea)
            .attr("fill", "url(#ask-gradient)")
            .attr("opacity", 0.8);
        
        // Draw bid line
        this.svg.append("path")
            .datum(bidData)
            .attr("class", "depth-line bid-line")
            .attr("d", this.bidLine)
            .attr("fill", "none")
            .attr("stroke", "#22c55e")
            .attr("stroke-width", 2);
        
        // Draw ask line
        this.svg.append("path")
            .datum(askData)
            .attr("class", "depth-line ask-line")
            .attr("d", this.askLine)
            .attr("fill", "none")
            .attr("stroke", "#ef4444")
            .attr("stroke-width", 2);
        
        // Add interaction
        this.addInteraction(bidData, askData);
        
        // Add labels
        this.addLabels();
    }
    
    processBidData(bids) {
        let cumulativeVolume = 0;
        return bids.map(bid => {
            cumulativeVolume += bid[1]; // quantity
            return {
                price: bid[0],
                volume: bid[1],
                cumulativeVolume: cumulativeVolume
            };
        }).reverse(); // Reverse for proper visualization
    }
    
    processAskData(asks) {
        let cumulativeVolume = 0;
        return asks.map(ask => {
            cumulativeVolume += ask[1]; // quantity
            return {
                price: ask[0],
                volume: ask[1],
                cumulativeVolume: cumulativeVolume
            };
        });
    }
    
    addInteraction(bidData, askData) {
        // Create overlay for mouse events
        const overlay = this.svg.append("rect")
            .attr("class", "overlay")
            .attr("width", this.width)
            .attr("height", this.height)
            .attr("fill", "none")
            .attr("pointer-events", "all");
        
        overlay.on("mousemove", (event) => {
            const [mouseX] = d3.pointer(event);
            const price = this.xScale.invert(mouseX);
            
            // Find closest data points
            const closestBid = this.findClosestPoint(bidData, price);
            const closestAsk = this.findClosestPoint(askData, price);
            
            // Update tooltip
            let tooltipContent = `<strong>Price: $${price.toFixed(2)}</strong><br>`;
            
            if (closestBid) {
                tooltipContent += `Bid Volume: ${closestBid.volume.toFixed(2)}<br>`;
                tooltipContent += `Bid Cumulative: ${closestBid.cumulativeVolume.toFixed(2)}`;
            }
            
            if (closestAsk) {
                tooltipContent += `<br>Ask Volume: ${closestAsk.volume.toFixed(2)}<br>`;
                tooltipContent += `Ask Cumulative: ${closestAsk.cumulativeVolume.toFixed(2)}`;
            }
            
            this.tooltip
                .html(tooltipContent)
                .style("visibility", "visible")
                .style("left", (event.pageX + 10) + "px")
                .style("top", (event.pageY - 28) + "px");
        });
        
        overlay.on("mouseout", () => {
            this.tooltip.style("visibility", "hidden");
        });
    }
    
    findClosestPoint(data, targetPrice) {
        if (!data || data.length === 0) return null;
        
        return data.reduce((closest, point) => {
            const currentDistance = Math.abs(point.price - targetPrice);
            const closestDistance = Math.abs(closest.price - targetPrice);
            return currentDistance < closestDistance ? point : closest;
        });
    }
    
    addLabels() {
        // Add axis labels
        this.svg.append("text")
            .attr("class", "axis-label")
            .attr("transform", "rotate(-90)")
            .attr("y", 0 - this.margin.left)
            .attr("x", 0 - (this.height / 2))
            .attr("dy", "1em")
            .style("text-anchor", "middle")
            .style("fill", "#9ca3af")
            .style("font-size", "12px")
            .text("Cumulative Volume");
        
        this.svg.append("text")
            .attr("class", "axis-label")
            .attr("transform", `translate(${this.width / 2}, ${this.height + this.margin.bottom - 10})`)
            .style("text-anchor", "middle")
            .style("fill", "#9ca3af")
            .style("font-size", "12px")
            .text("Price ($)");
        
        // Add legend
        const legend = this.svg.append("g")
            .attr("class", "legend")
            .attr("transform", `translate(${this.width - 100}, 20)`);
        
        legend.append("rect")
            .attr("x", 0)
            .attr("y", 0)
            .attr("width", 15)
            .attr("height", 15)
            .attr("fill", "#22c55e")
            .attr("opacity", 0.6);
        
        legend.append("text")
            .attr("x", 20)
            .attr("y", 12)
            .style("fill", "#9ca3af")
            .style("font-size", "12px")
            .text("Bids");
        
        legend.append("rect")
            .attr("x", 0)
            .attr("y", 20)
            .attr("width", 15)
            .attr("height", 15)
            .attr("fill", "#ef4444")
            .attr("opacity", 0.6);
        
        legend.append("text")
            .attr("x", 20)
            .attr("y", 32)
            .style("fill", "#9ca3af")
            .style("font-size", "12px")
            .text("Asks");
    }
    
    clear() {
        this.svg.selectAll(".depth-area").remove();
        this.svg.selectAll(".depth-line").remove();
        this.svg.selectAll(".axis-label").remove();
        this.svg.selectAll(".legend").remove();
    }
    
    updateSize(newWidth, newHeight) {
        this.width = newWidth - this.margin.left - this.margin.right;
        this.height = newHeight - this.margin.top - this.margin.bottom;
        
        this.svg.attr("width", newWidth).attr("height", newHeight);
        
        this.xScale.range([0, this.width]);
        this.yScale.range([this.height, 0]);
        
        this.xAxisGroup.attr("transform", `translate(0,${this.height})`);
    }
}

// Export for use in main application
window.DepthChart = DepthChart;
